---
title: Pixel Art 3D Model Generator
emoji: 🧱
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: 5.34.0
app_file: app.py
pinned: false
---

# 🎨 Pixel Art 3D Model Generator

Convert regular images into LEGO-style 3D pixel art models, perfect for color 3D printing.

## ✨ Key Features

- 🧱 **LEGO-style Effects**: Generate block pixel-style 3D models
- 🎨 **Color 3D Printing Optimized**: Support multi-color layer separation
- 👀 **Preview Function**: View effects before generating STL
- ⚙️ **Rich Parameter Controls**: Brightness, contrast, edge enhancement, etc.
- 📦 **Direct STL Output**: Download STL files directly

## 🚀 Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
python app.py
```

Then open the displayed local address in your browser (usually `http://127.0.0.1:7860`).

## 📖 Usage Guide

### Workflow

1. **Upload Image**: Select the image file to convert
2. **Adjust Parameters**: Set color count, pixel density, and other parameters
3. **Generate Preview**: View the color quantization effect
4. **Generate Model**: Click to generate STL model when satisfied
5. **Download File**: Get the STL model file directly

### Parameter Description

#### 🎨 Color Settings
- **Color Count**: Number of colors in the final model (2-16), 4-8 recommended for best results

#### 📏 Model Parameters
- **Pixel Density**: Number of pixels per millimeter, affects model detail
- **Layer Height**: Thickness of each color layer (millimeters)

#### 🔧 Image Processing
- **Brightness Adjustment**: Adjust overall image brightness
- **Contrast**: Adjust image contrast
- **Edge Enhancement**: Highlight image edges
- **Blur Processing**: Smooth image details
- **Smoothing**: Reduce color noise

### Use Cases

- 🎯 **Cartoon Images**: Animated characters, simple graphics
- 🏢 **Logo Design**: Company logos, brand icons
- 🎮 **Game Pixel Art**: 8-bit, 16-bit style images
- 🎨 **Art Creation**: Pixel art works

## 📦 Output Files

- Direct download of `pixel_art_model.stl` - 3D printing model file

## 🔧 Technical Features

- **Intelligent Color Quantization**: Uses K-means clustering algorithm to optimize color distribution
- **Rectangle Optimization**: Automatically merges adjacent pixels to reduce triangle count
- **Standard STL Format**: Compatible with all mainstream 3D printing software
- **Memory Optimization**: Supports large image processing

## 💡 Printing Recommendations

- **Recommended Layer Height**: 0.2-0.3 millimeters
- **Print Direction**: Z-axis upward printing recommended
- **Support Structure**: Usually no support needed
- **Post-processing**: Can be sanded and painted

## 🛠️ Tech Stack

- **Python 3.7+**
- **Gradio**: Web interface framework
- **PIL/Pillow**: Image processing
- **NumPy**: Numerical computing
- **OpenCV**: Computer vision
- **scikit-learn**: Machine learning algorithms

## 📄 License

This project is licensed under the MIT License.

## 🤝 Contributing

Welcome to submit Issues and Pull Requests!

## 📞 Support

For questions or suggestions, please create Issues or contact the developers. 