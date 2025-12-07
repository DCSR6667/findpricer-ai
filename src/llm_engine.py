from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
import os
from src.rag_pipeline import get_retriever
from src.serper_tool import search_serper, format_serper_results
from src.config import OPENAI_API_KEY, DATA_DIR

def process_query(user_query: str):
    """
    Main logic to process user query using Dynamic RAG.
    """
    
    # 1. Fetch relevant documents from RAG
    print("Retrieving from RAG...")
    try:
        retriever = get_retriever()
        rag_docs = retriever.invoke(user_query)
        rag_context = "\n\n".join([doc.page_content for doc in rag_docs])
    except Exception as e:
        print(f"RAG Retrieval failed (DB might be empty): {e}")
        rag_context = "No internal knowledge base data available."

    # 2. Fetch real-time data using Serper API
    # We determine intent slightly to optimize Serper call, or just search query
    print("Fetching from Serper...")
    
    # If query implies "buy" or "price", use shopping search, else general
    is_shopping = any(keyword in user_query.lower() for keyword in ["buy", "price", "cost", "cheap", "deal", "seller"])
    search_type = "shopping" if is_shopping else "search"
    
    serper_data = search_serper(user_query, type=search_type)
    serper_context = format_serper_results(serper_data)

    # 5. Store Serper results back into RAG (Continuous Learning)
    # We save the new data as a markdown file so it gets indexed on the next app restart.
    if serper_context and "Error" not in serper_context:
        import time
        from langchain_core.documents import Document
        # Create a simple safe filename from query
        filename = "".join([c if c.isalnum() else "_" for c in user_query])[:50]
        filepath = os.path.join(DATA_DIR, "updates", f"{filename}_{int(time.time())}.md")
        
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# Query: {user_query}\n\n{serper_context}")
            print(f"saved new knowledge to {filepath}")
        except Exception as e:
            print(f"Failed to save update: {e}")

    # 3. Merge contexts
    final_context = f"""
    === INTERNAL KNOWLEDGE BASE (Product Specs & Seller Info) ===
    {rag_context}
    
    === REAL-TIME WEB DATA (Current Prices & Listings) ===
    {serper_context}
    """
    
    # 4. Generate Answer with LLM
    if not OPENAI_API_KEY:
         return "Error: OPENAI_API_KEY not set. Please set it in your .env file."

    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=OPENAI_API_KEY)
    
    template = """You are PriceFinder AI, an expert shopping assistant.
    
    Use the provided context to answer the user's request.
    
    Context:
    {context}
    
    User Request: {question}
    
    Instructions:
    1. If the user asks for product info, combine specs from the internal base with real-time details.
    2. If the user wants to buy or find the best price, compare the Internal Knowledge (if any sellers listed) with Real-Time Web Data.
    3. Highlight the "Cheapest Seller" clearly.
    4. Provide a neat "Price Comparison Table" if multiple prices are available.
    5. Be concise, professional, and helpful.
    
    Answer:"""
    
    prompt = ChatPromptTemplate.from_template(template)
    
    chain = (
        {"context": lambda x: final_context, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    
    response = chain.invoke(user_query)
    return response
