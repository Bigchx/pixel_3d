import gradio as gr
import gradio.themes as gr_themes
import tempfile
import os
import shutil
from PIL import Image
from pixel import PixelCore


def update_file_visibility(n_colors):
    """根据颜色数量更新文件组件可见性"""
    visibility = []
    for i in range(8):
        visibility.append(gr.update(visible=(i < n_colors)))
    return visibility


def generate_pixel_preview(
    image,
    n_colors,
    brightness,
    contrast,
    enable_edges,
    enable_blur,
    blur_radius,
    enable_smoothing,
    smoothing_radius,
):
    if image is None:
        return None, "Please upload an image first!", gr.Button(visible=False)

    try:
        temp_dir = tempfile.mkdtemp()
        input_path = os.path.join(temp_dir, "input.png")
        image.save(input_path)

        processor = PixelCore()
        from pixel import ImageProcessor, ColorQuantizer

        processed_image = image.copy()
        processed_image = processor.processor.adjust_brightness_contrast(
            processed_image, brightness, contrast
        )

        if enable_edges:
            processed_image = processor.processor.find_edges(processed_image)

        if enable_blur:
            processed_image = processor.processor.blur_image(
                processed_image, blur_radius
            )

        quantizer = ColorQuantizer(n_colors, 50)
        quantized_image, layer_images = quantizer.quantize(processed_image)

        effects_applied = []
        if brightness != 0:
            effects_applied.append("Brightness Adjustment")
        if contrast != 1.0:
            effects_applied.append("Contrast Adjustment")
        if enable_edges:
            effects_applied.append("Edge Enhancement")
        if enable_blur:
            effects_applied.append("Blur Processing")

        preview_msg = f"""
        ✅ Preview generated successfully!
        
        📊 Processing Info:
        - Original Size: {image.width} × {image.height}
        - Color Count: {n_colors}
        - Applied Effects: {', '.join(effects_applied) if effects_applied else 'None'}
        
        👀 Check preview effect, click "Generate STL Model" when satisfied
        """

        return (
            quantized_image,
            preview_msg,
            gr.Button("🚀 Generate STL Model", visible=True, variant="primary"),
        )

    except Exception as e:
        return None, f"❌ Preview generation failed: {str(e)}", gr.Button(visible=False)


def generate_pixel_stl(
    image,
    n_colors,
    pixels_per_mm,
    layer_height,
    brightness,
    contrast,
    enable_edges,
    enable_blur,
    blur_radius,
    enable_smoothing,
    smoothing_radius,
):
    if image is None:
        return [None] * 8 + ["请先生成预览!"]

    try:
        temp_dir = tempfile.mkdtemp()
        input_path = os.path.join(temp_dir, "input.png")
        image.save(input_path)

        processor = PixelCore()
        stl_output_base = os.path.join(temp_dir, "pixel_art_model.stl")

        stl_files = processor.process_image_to_stl(
            image_path=input_path,
            output_filename=stl_output_base,
            brightness=brightness,
            contrast=contrast,
            enable_edges=enable_edges,
            enable_blur=enable_blur,
            blur_radius=blur_radius,
            enable_smoothing=enable_smoothing,
            smoothing_radius=smoothing_radius,
            n_colors=n_colors,
            pixels_per_mm=pixels_per_mm,
            layer_height=layer_height,
        )

        # 为每个STL文件创建显示用的列表
        file_info = []
        for i, stl_file in enumerate(stl_files):
            file_info.append(f"颜色{i+1}: {os.path.basename(stl_file)}")

        success_msg = f"""
        ✅ 像素艺术3D模型生成成功!
        
        📊 模型信息:
        - 颜色数量: {n_colors}
        - 像素密度: {pixels_per_mm} pixels/mm
        - 层高: {layer_height} mm
        - 图像尺寸: {image.width} × {image.height}
        
        📁 生成的STL文件:
        {chr(10).join(file_info)}
        
        💡 每个颜色都生成了单独的STL文件，可以用不同颜色的耗材分别打印
        """

        # 准备返回值：最多8个文件槽位 + 状态消息
        results = []
        for i in range(8):
            if i < len(stl_files):
                results.append(stl_files[i])
            else:
                results.append(None)
        results.append(success_msg)

        return results

    except Exception as e:
        return [None] * 8 + [f"❌ STL生成失败: {str(e)}"]


with gr.Blocks(title="Pixel Art 3D Model Generator", theme=gr_themes.Default()) as demo:
    gr.Markdown(
        """
    # 🎨 Pixel Art 3D Model Generator
    
    Convert regular images into LEGO-style 3D pixel art models, perfect for color 3D printing.
    
    ✨ **Key Features**:
    - 🧱 LEGO-style 3D effects
    - 🎨 Perfect for color 3D printing
    - 👀 Preview feature - view effects before generating
    - ⚙️ Rich parameter adjustment options
    """
    )

    with gr.Row():
        with gr.Column():
            pixel_image = gr.Image(type="pil", label="Upload Image")

            gr.Markdown("### 🎨 Color Settings")
            n_colors = gr.Slider(2, 16, value=8, step=1, label="Color Count")

            gr.Markdown("### 📏 Model Parameters")
            pixels_per_mm = gr.Slider(
                1.0, 20.0, value=10.0, step=0.5, label="Pixel Density (pixels/mm)"
            )
            layer_height = gr.Slider(
                0.1, 2.0, value=0.4, step=0.1, label="Layer Height (mm)"
            )

            gr.Markdown("### 🔧 Image Processing")
            brightness = gr.Slider(
                -50, 50, value=0, step=5, label="Brightness Adjustment"
            )
            contrast = gr.Slider(0.5, 3.0, value=1.0, step=0.1, label="Contrast")

            with gr.Row():
                enable_edges = gr.Checkbox(label="Edge Enhancement")
                enable_blur = gr.Checkbox(label="Blur Processing")
                enable_smoothing = gr.Checkbox(label="Smoothing")

            blur_radius = gr.Slider(
                1, 5, value=1, step=1, label="Blur Radius", visible=False
            )
            smoothing_radius = gr.Slider(
                1, 5, value=1, step=1, label="Smoothing Radius", visible=False
            )

            def toggle_blur(enabled):
                return gr.update(visible=enabled)

            def toggle_smoothing(enabled):
                return gr.update(visible=enabled)

            enable_blur.change(toggle_blur, inputs=[enable_blur], outputs=[blur_radius])
            enable_smoothing.change(
                toggle_smoothing, inputs=[enable_smoothing], outputs=[smoothing_radius]
            )

            with gr.Row():
                pixel_preview_btn = gr.Button(
                    "👀 Generate Preview", variant="secondary"
                )
                pixel_generate_btn = gr.Button(
                    "🚀 Generate STL Model", variant="primary", visible=False
                )

        with gr.Column():
            pixel_preview = gr.Image(label="Preview Image")
            pixel_result_1 = gr.File(label="颜色1 STL文件", visible=False)
            pixel_result_2 = gr.File(label="颜色2 STL文件", visible=False)
            pixel_result_3 = gr.File(label="颜色3 STL文件", visible=False)
            pixel_result_4 = gr.File(label="颜色4 STL文件", visible=False)
            pixel_result_5 = gr.File(label="颜色5 STL文件", visible=False)
            pixel_result_6 = gr.File(label="颜色6 STL文件", visible=False)
            pixel_result_7 = gr.File(label="颜色7 STL文件", visible=False)
            pixel_result_8 = gr.File(label="颜色8 STL文件", visible=False)
            pixel_status = gr.Textbox(label="Processing Status", max_lines=10)

    # 根据颜色数量动态显示文件组件
    n_colors.change(
        update_file_visibility,
        inputs=[n_colors],
        outputs=[
            pixel_result_1,
            pixel_result_2,
            pixel_result_3,
            pixel_result_4,
            pixel_result_5,
            pixel_result_6,
            pixel_result_7,
            pixel_result_8,
        ],
    )

    pixel_preview_btn.click(
        generate_pixel_preview,
        inputs=[
            pixel_image,
            n_colors,
            brightness,
            contrast,
            enable_edges,
            enable_blur,
            blur_radius,
            enable_smoothing,
            smoothing_radius,
        ],
        outputs=[pixel_preview, pixel_status, pixel_generate_btn],
    )

    pixel_generate_btn.click(
        generate_pixel_stl,
        inputs=[
            pixel_image,
            n_colors,
            pixels_per_mm,
            layer_height,
            brightness,
            contrast,
            enable_edges,
            enable_blur,
            blur_radius,
            enable_smoothing,
            smoothing_radius,
        ],
        outputs=[
            pixel_result_1,
            pixel_result_2,
            pixel_result_3,
            pixel_result_4,
            pixel_result_5,
            pixel_result_6,
            pixel_result_7,
            pixel_result_8,
            pixel_status,
        ],
    )

    gr.Markdown(
        """
    ## 📖 Usage Guide
    
    ### 🚀 Workflow
    1. **Upload Image**: Select the image to convert
    2. **Adjust Parameters**: Fine-tune various settings as needed
    3. **Generate Preview**: View processing effects first
    4. **Generate Model**: Create STL file when satisfied with preview
    
    ### 🎨 Pixel Art Style Features
    - **Suitable Images**: Cartoon images, simple graphics, logos, etc.
    - **Style Characteristics**: LEGO-style 3D effects, perfect for color 3D printing
    - **Recommended Settings**: Use fewer colors (4-8) for best results
    - **Preview Function**: Shows color quantization effects
    
    ### 📦 File Output
    - Direct download of STL model file
    - STL file can be used directly for 3D printing
    - Recommended layer height: 0.2-0.3 millimeters
    
    ### 💡 Usage Tips
    - Always generate preview first to avoid wasting time on unsatisfactory STL files
    - Pixel art style works best with simple images
    - Regenerate preview after adjusting parameters to see changes
    """
    )


if __name__ == "__main__":
    demo.launch()
