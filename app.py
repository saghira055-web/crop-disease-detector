from flask import Flask, render_template, request, jsonify
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
import os
import time
import requests  # Google Drive se download karne ke liye zaroori hai

app = Flask(__name__)

# 🌐 GOOGLE DRIVE MODEL DOWNLOAD SETUP
MODEL_URL = "https://docs.google.com/uc?export=download&id=1PWWbEkt8VD5AiHqfSl9YoWRKrnOV8akJ"
MODEL_PATH = 'all_plant_disease_model.keras'

# Agar Render server par model pehle se download nahi hai, toh download karein
if not os.path.exists(MODEL_PATH):
    print("[SERVER INITIATIVE] Downloading model from Google Drive... Please wait.")
    try:
        response = requests.get(MODEL_URL, stream=True)
        with open(MODEL_PATH, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        print("[SERVER SUCCESS] Model downloaded successfully!")
    except Exception as e:
        print(f"[SERVER ERROR] Download failed: {str(e)}")

# 1. Model Loading
model = load_model(MODEL_PATH)

UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Colab ki EXACT Alphanumeric Class Mapping
CLASS_MAPPING = {
    0: 'Pepper__bell___Bacterial_spot',
    1: 'Pepper__bell___healthy',
    2: 'Potato___Early_blight',
    3: 'Potato___Late_blight',
    4: 'Potato___healthy',
    5: 'Tomato_Bacterial_spot',
    6: 'Tomato_Early_blight',
    7: 'Tomato_Late_blight',
    8: 'Tomato_Leaf_Mold',
    9: 'Tomato_Septoria_leaf_spot',
    10: 'Tomato_Spider_mites_Two_spotted_spider_mite',
    11: 'Tomato__Target_Spot',
    12: 'Tomato__Tomato_YellowLeaf__Curl_Virus',
    13: 'Tomato__Tomato_mosaic_virus',
    14: 'Tomato_healthy'
}

# 💊 HARDCODED MEDICINE & REMEDY MAPPING
MEDICINE_MAPPING = {
    'Pepper__bell___Bacterial_spot': {
        'medicine': 'Copper-based Fungicide Spray (e.g., Kocide ya Nordox)',
        'treatment': 'Mutasira (infected) paton ko kaat kar paude se door kar dein aur khet mein pani ka thehrao kam karein.'
    },
    'Pepper__bell___healthy': {
        'medicine': 'N/A (Koi spray zaroorat nahi hai)',
        'treatment': 'Aapka pauda bilkul sehat mand hai! Behtar barhat ke liye Nitrogen aur Phosphorus khad (fertilizer) waqt par dein.'
    },
    'Potato___Early_blight': {
        'medicine': 'Mancozeb, Chlorothalonil, ya Mancozeb+Metalaxyl spray',
        'treatment': 'Paudon ke darmiyan munasib fasla rakhein taake hawa ka rasta banay aur naye paton par copper spray karein.'
    },
    'Potato___Late_blight': {
        'medicine': 'Ridomil Gold ya Cymoxanil based Fungicide',
        'treatment': 'Yeh boht tezi se phailti hai! Fasal ko dry rakhein aur raat ke waqt pani dene se parhez karein.'
    },
    'Potato___healthy': {
        'medicine': 'N/A (Koi spray zaroorat nahi hai)',
        'treatment': 'Aloo ka pauda bilkul healthy hai. Waqt par gohdi (weeding) karein aur mitti ko nam rakhein.'
    },
    'Tomato_Bacterial_spot': {
        'medicine': 'Copper Fungicide mixed with Mancozeb spray',
        'treatment': 'Bimari ko mazeed phailne se rokne ke liye oopar se pani (overhead irrigation) dene ke bajaye jadoon mein pani dein.'
    },
    'Tomato_Early_blight': {
        'medicine': 'Amistar Top (Azoxystrobin+Difenoconazole) ya Mancozeb',
        'treatment': 'Zameen se lagte hue mutasira nichle paton ko kaat dein taake mitti ki fungas oopar na charh sake.'
    },
    'Tomato_Late_blight': {
        'medicine': 'Metalaxyl-M + Mancozeb (Ridomil Gold)',
        'treatment': 'Thand aur nami mein yeh fungas phailti hai. Mutasira paude ko foran ukhad kar jala dein taake baqi fasal bach sake.'
    },
    'Tomato_Leaf_Mold': {
        'medicine': 'Chlorothalonil ya Difenoconazole fungicide spray',
        'treatment': 'Hawa ka guzraao (ventilation) behtar karein aur paude par spray tabhi karein jab dhoop nikli hui ho.'
    },
    'Tomato_Septoria_leaf_spot': {
        'medicine': 'Copper Fungicide ya Chlorothalonil spray',
        'treatment': 'Paton par pani girne se parhez karein aur fasal ki katayi ke baad zameen ki achhi tarah safayi karein.'
    },
    'Tomato_Spider_mites_Two_spotted_spider_mite': {
        'medicine': 'Abamectin (Miticide/Acaricide) ya Neem Oil spray',
        'treatment': 'Yeh barreek keeray hote hain jo patay ka ras chooste hain. Paudon par tez pani ki dhaar marein taake jale saaf ho sakein.'
    },
    'Tomato__Target_Spot': {
        'medicine': 'Corynet (Pyraclostrobin) ya Mancozeb spray',
        'treatment': 'Paude ke gird safayi rakhein aur purani fasal ke baqayaat ko khet se door phenk dein.'
    },
    'Tomato__Tomato_YellowLeaf__Curl_Virus': {
        'medicine': 'Imidacloprid ya Acetamiprid (Whitefly ko control karne ke liye)',
        'treatment': 'Yeh virus makhon (Whiteflies) se phailta hai. Paudon ke gird yellow sticky traps lagayein taake makhian control hon.'
    },
    'Tomato__Tomato_mosaic_virus': {
        'medicine': 'N/A (Virus ka koi direct ilaaj nahi hai)',
        'treatment': 'Mutasira paude ko foran jadoon samet nikal kar jala dein. Kam karte waqt haath sabun se dhoyen kyunki yeh chhune se phailta hai.'
    },
    'Tomato_healthy': {
        'medicine': 'N/A (Koi spray zaroorat nahi hai)',
        'treatment': 'Tamatar ka pauda bilkul healthy hai! Phool aane par Potassium khad dein taake tamatar ka size achha bane.'
    }
}

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'Koi file nahi mili'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Koi image select nahi ki gayi'}), 400

    if file:
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
            
        timestamp = int(time.time())
        unique_filename = f"{timestamp}_{file.filename}"
        
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(file_path)

        # 🛠️ ADVANCED PREPROCESSING
        img = image.load_img(file_path, target_size=(256, 256))
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0)
        img_array = img_array / 255.0 

        # 🧠 REAL prediction from your trained model
        predictions = model.predict(img_array)
        predicted_class_index = int(np.argmax(predictions[0]))
        
        predicted_class_name = CLASS_MAPPING.get(predicted_class_index, "Unknown")
        confidence = float(np.max(predictions[0]) * 100)

        # 💊 Medicine aur Treatment fetch karna hardcoded dictionary se
        remedy_info = MEDICINE_MAPPING.get(predicted_class_name, {
            'medicine': 'N/A',
            'treatment': 'Is bimari ke mutabiq koi khas data maujood nahi.'
        })

        # Console log for debugging
        print(f"[REAL MODEL RUN] Class: {predicted_class_name} ({confidence:.2f}%)")
        print(f"[MEDICINE] {remedy_info['medicine']}")

        # JSON response mein data shamil hai
        return jsonify({
            'class': predicted_class_name,
            'confidence': f"{confidence:.2f}%",
            'medicine': remedy_info['medicine'],
            'treatment': remedy_info['treatment'],
            'image_url': file_path.replace('\\', '/')
        })

if __name__ == '__main__':
    app.run(debug=True)
