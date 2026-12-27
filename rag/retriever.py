# SECURITY CONSIDERATION:
# Cloud-based embedding generation may transmit the entire
# knowledge base to an external service during indexing.
#
# Documents should be classified and sensitive information
# removed before external processing.
#
# Semantic similarity determines relevance, not authorisation.
# Retrieved nodes must be subject to appropriate access controls
# before being forwarded to the LLM.
#
# This prototype uses fictional, non-sensitive documents.

import os
from dotenv import load_dotenv
from pathlib import Path
from llama_index.core import SimpleDirectoryReader
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core.schema import MetadataMode
from llama_index.core import VectorStoreIndex
from llama_index.readers.file import PDFReader
from rag.ocr_reader import PNGReader


# SECURITY CONTROL: Least privilege
# The document directory is defined by the application.
# Neither the user nor the LLM can supply a filesystem path.

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# SECURITY: Filter low-similarity nodes before LLM processing.
# Experimental threshold balances data minimisation and retrieval accuracy.
# Similarity does not guarantee answerability or authorisation.

MIN_SIMILARITY = 0.45

def build_index() -> VectorStoreIndex:

    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is not configured.")

    # Allowlist approved file extensions and disable recursive traversal.
    # Extension filtering does not validate file contents.

    reader = SimpleDirectoryReader(
        input_dir=str(DATA_DIR),
        required_exts=[".txt", ".pdf", ".png"],
        recursive=False,
        file_extractor={
            ".pdf": PDFReader(),
            ".png": PNGReader()
        },
        raise_on_error=True
    )

    documents = reader.load_data()


    print(f"Loaded {len(documents)} documents.")

    for document in documents:
        print(document.metadata.get("file_name"))

    # Smaller chunks support data minimisation during retrieval.
    # Overlap helps preserve context across chunk boundaries.

    splitter = SentenceSplitter(
        chunk_size=128,
        chunk_overlap=16
    )

    nodes = splitter.get_nodes_from_documents(documents)

    print(f"Created {len(nodes)} nodes.")

    # Retain filesystem paths locally but exclude them from model inputs.
    for node in nodes:
        node.excluded_embed_metadata_keys.append("file_path")
        node.excluded_llm_metadata_keys.append("file_path")

    for node in nodes:
        print(
            f"Source: {node.metadata.get('file_name')} | "
            f"Characters: {len(node.text)}"
        )
        

    embed_model = OpenAIEmbedding(
        model="text-embedding-3-small"
    )

    for node in nodes:
        file_path = node.metadata["file_path"]

        assert file_path not in node.get_content(
            metadata_mode=MetadataMode.EMBED
        )

        assert file_path not in node.get_content(
            metadata_mode=MetadataMode.LLM
        )

    print("Metadata exclusion tests passed.")

    index = VectorStoreIndex(
        nodes,
        embed_model=embed_model
    )

    print("Vector index created successfully.")

    return index


# SECURITY: Retain application-level control over retrieved context.
def retrieve_context(index: VectorStoreIndex, query: str):
    retriever = index.as_retriever(
        similarity_top_k=2
    )

    retrieved_nodes = retriever.retrieve(query)

    print(f"Retrieved {len(retrieved_nodes)} candidate nodes.")

    retrieved_nodes = [
        result for result in retrieved_nodes
        if result.score is not None
        and result.score >= MIN_SIMILARITY
    ]

    return retrieved_nodes


def main():
    index = build_index()

    query = "How much will I be charged if I return my vehicle with a missing EV charging cable and a damaged alloy wheel?"

    retrieved_nodes = retrieve_context(index, query)

    print(f"\nQuery: {query}")
    print(f"Accepted {len(retrieved_nodes)} nodes after filtering.")

    for result in retrieved_nodes:
        print(f"\nSource: {result.node.metadata.get('file_name')}")
        print(f"Similarity score: {result.score:.4f}")
        print(result.node.text)


if __name__ == "__main__":
    main()