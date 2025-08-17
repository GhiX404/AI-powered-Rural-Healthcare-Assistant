import faiss
import pickle
from sentence_transformers import SentenceTransformer
import torch

def load_rag_resources():
    index = faiss.read_index("rag_module/rag_index_combined.faiss")
    with open("rag_module/rag_corpus_combined.pkl", "rb") as f:
        corpus = pickle.load(f)
    embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return index, corpus, embedder

index, corpus, embedder = load_rag_resources()

def get_top_k_docs(query, k=3):
    query_embedding = embedder.encode([query])
    D, I = index.search(query_embedding, k)
    return [corpus[i] for i in I[0]]

def build_rag_prompt(query, retrieved_docs):
    context = "\n".join(retrieved_docs)
    prompt = (
        f"<|user|>: Based on the following information from verified medical sources:\n\n"
        f"{context}\n\nAnswer this user query clearly and in simple terms:\n{query}\n\n<|assistant|>:"
    )
    return prompt

def rag_infer(query, model, tokenizer, max_new_tokens=300):
    docs = get_top_k_docs(query)
    prompt = build_rag_prompt(query, docs)
    inputs = tokenizer(prompt, return_tensors="pt")
    device = next(model.parameters()).device
    inputs = {k: v.to(device) for k, v in inputs.items()}
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            temperature=0.7,
            top_p=0.9,
            eos_token_id=tokenizer.eos_token_id,
            pad_token_id=tokenizer.eos_token_id,
        )
    decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)
    # Only return the assistant's answer
    if "<|assistant|>:" in decoded:
        return decoded.split("<|assistant|>:")[-1].strip()
    return decoded.strip() 