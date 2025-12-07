import gradio as gr
import sys
import os
from src.llm_engine import process_query
from src.rag_pipeline import initialize_vector_db

# Ensure the root directory is in python path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

def start_app():
    # Initialize DB on startup (optional, better to have a separate script but good for demo)
    print("Initializing Knowledge Base...")
    initialize_vector_db()
    
    with gr.Blocks(theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            """
            # 🛍️ PriceFinder AI
            ### Find the Best Prices & Sellers dynamically with RAG + Real-Time Search
            """
        )
        
        with gr.Row():
            with gr.Column(scale=4):
                user_input = gr.Textbox(
                    placeholder="E.g., 'Best price for iPhone 15 Pro Max' or 'Where to buy Sony WH-1000XM5?'",
                    label="What are you looking for?"
                )
                submit_btn = gr.Button("Find Best Deal", variant="primary")
            
        with gr.Row():
            output_display = gr.Markdown(label="Results")
            
        submit_btn.click(
            fn=process_query,
            inputs=user_input,
            outputs=output_display
        )
        
        user_input.submit(
            fn=process_query,
            inputs=user_input,
            outputs=output_display
        )

        gr.Markdown("---")
        gr.Markdown("*Powered by LangChain, ChromaDB, Serper, and OpenAI*")

    return demo

if __name__ == "__main__":
    app = start_app()
    app.launch()
