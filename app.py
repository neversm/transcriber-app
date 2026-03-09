import os
from flask import Flask, request, jsonify, render_template
import base64
import io
from openai import OpenAI  # pip install openai
import fitz  # pip install pymupdf
from PIL import Image

app = Flask(__name__)

# SECURITY: We do NOT hardcode the key here anymore! 
# We pull it securely from the cloud server's hidden variables.
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")

# Initialize GitHub Models Client
client = OpenAI(
    base_url="https://models.inference.ai.azure.com",
    api_key=GITHUB_TOKEN,
)

# You can also use "Llama-3.2-90B-Vision-Instruct" here!
MODEL = "gpt-4o"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/transcribe', methods=['POST'])
def transcribe():
    # Security check: if the token isn't set on the server, fail gracefully
    if not GITHUB_TOKEN:
        return jsonify({'error': 'Server configuration error: GITHUB_TOKEN is missing.'}), 500

    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filename = file.filename.lower()
    
    try:
        base64_images =[]

        # 1. HANDLE PDF FILES
        if filename.endswith('.pdf'):
            pdf_bytes = file.read()
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                zoom_matrix = fitz.Matrix(2, 2)
                pix = page.get_pixmap(matrix=zoom_matrix)
                
                img_bytes = pix.tobytes("jpeg")
                base64_img = base64.b64encode(img_bytes).decode('utf-8')
                base64_images.append(base64_img)
                
            doc.close()

        # 2. HANDLE IMAGE FILES
        elif filename.endswith(('.png', '.jpg', '.jpeg')):
            image_bytes = file.read()
            Image.open(io.BytesIO(image_bytes)).verify()
            
            base64_img = base64.b64encode(image_bytes).decode('utf-8')
            base64_images.append(base64_img)
            
        else:
            return jsonify({'error': 'Unsupported file type. Please upload a PDF or Image.'}), 400

        # 3. PREPARE THE PROMPT FOR GITHUB MODELS
        content =[
            {
                "type": "text",
                "text": (
                    "Accurately transcribe all handwritten text visible in the provided document/image(s). "
                    "Preserve original line breaks, indentation, punctuation, and formatting as much as possible. "
                    "Do not add any extra commentary, explanations, markdown, or filler text. "
                    "Output ONLY the transcribed raw text."
                )
            }
        ]

        for b64_img in base64_images:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{b64_img}"
                }
            })

        # Call GitHub Models API
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            temperature=0.2,
            max_tokens=3000
        )

        transcribed_text = response.choices[0].message.content.strip()
        return jsonify({'text': transcribed_text})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Required for Render hosting
if __name__ == '__main__':
    # Listen on all public IPs (0.0.0.0) so the web host can route traffic
    app.run(host='0.0.0.0', port=5000)