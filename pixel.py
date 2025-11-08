import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
from sklearn.cluster import KMeans
import struct
import math
import os
from typing import List, Tuple, Optional
import cv2


class ImageProcessor:
    
    @staticmethod
    def adjust_brightness_contrast(image: Image.Image, brightness: float = 0.0, contrast: float = 1.0) -> Image.Image:
        if brightness != 0:
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(1 + brightness / 100.0)
        
        if contrast != 1.0:
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(contrast)
        
        return image
    
    @staticmethod
    def find_edges(image: Image.Image) -> Image.Image:
        img_array = np.array(image)
        
        kernel = np.array([[-1, -1, -1],
                          [-1,  9, -1],
                          [-1, -1, -1]])
        
        result = np.zeros_like(img_array)
        for i in range(3):
            channel = img_array[:, :, i]
            convolved = cv2.filter2D(channel, -1, kernel)
            result[:, :, i] = np.clip(convolved, 0, 255)
        
        return Image.fromarray(result.astype(np.uint8))
    
    @staticmethod
    def blur_image(image: Image.Image, blur_radius: int = 1) -> Image.Image:
        return image.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    
    @staticmethod
    def add_noise(image: Image.Image, mean: float = 0, variance: float = 10) -> Image.Image:
        img_array = np.array(image, dtype=np.float32)
        noise = np.random.normal(mean * 2.55, variance, img_array.shape)
        noisy_img = img_array + noise
        noisy_img = np.clip(noisy_img, 0, 255)
        
        return Image.fromarray(noisy_img.astype(np.uint8))
    
    @staticmethod
    def smoothing_filter(image: Image.Image, smoothing_radius: int = 1) -> Image.Image:
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        result = np.zeros_like(img_array)
        
        for y in range(height):
            for x in range(width):
                y_min = max(0, y - smoothing_radius)
                y_max = min(height, y + smoothing_radius + 1)
                x_min = max(0, x - smoothing_radius)
                x_max = min(width, x + smoothing_radius + 1)
                
                neighborhood = img_array[y_min:y_max, x_min:x_max]
                colors, counts = np.unique(neighborhood.reshape(-1, 3), axis=0, return_counts=True)
                most_frequent_color = colors[np.argmax(counts)]
                
                result[y, x] = most_frequent_color
        
        return Image.fromarray(result)


class ColorQuantizer:
    
    def __init__(self, n_colors: int = 8, max_iterations: int = 50):
        self.n_colors = n_colors
        self.max_iterations = max_iterations
        self.cluster_centers_ = None
        
    def quantize(self, image: Image.Image) -> Tuple[Image.Image, List[Image.Image]]:
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        
        pixels = img_array.reshape(-1, 3)
        valid_pixels = pixels[pixels.sum(axis=1) > 0]
        
        if len(valid_pixels) == 0:
            raise ValueError("No valid pixels found in image")
        
        kmeans = KMeans(n_clusters=self.n_colors, max_iter=self.max_iterations, random_state=42, n_init=10)
        labels = kmeans.fit_predict(valid_pixels)
        self.cluster_centers_ = kmeans.cluster_centers_.astype(int)
        
        quantized_pixels = np.zeros_like(pixels)
        valid_mask = pixels.sum(axis=1) > 0
        
        for i, pixel in enumerate(pixels):
            if valid_mask[i]:
                distances = np.linalg.norm(self.cluster_centers_ - pixel, axis=1)
                closest_center = np.argmin(distances)
                quantized_pixels[i] = self.cluster_centers_[closest_center]
        
        quantized_img = quantized_pixels.reshape(height, width, 3)
        quantized_image = Image.fromarray(quantized_img.astype(np.uint8))
        
        layer_images = self._create_layer_images(quantized_img, height, width)
        
        print(f"Color quantization completed: {self.n_colors} colors, {self.max_iterations} iterations")
        
        return quantized_image, layer_images
    
    def _create_layer_images(self, quantized_img: np.ndarray, height: int, width: int) -> List[Image.Image]:
        layer_images = []
        
        for i, center_color in enumerate(self.cluster_centers_):
            layer = np.zeros((height, width), dtype=np.uint8)
            mask = np.all(quantized_img == center_color, axis=2)
            layer[mask] = 255
            
            layer_images.append(Image.fromarray(layer, mode='L'))
        
        return layer_images


class STLGenerator:
    
    def __init__(self, pixels_per_mm: float = 10.0, layer_height: float = 0.4):
        self.pixels_per_mm = pixels_per_mm
        self.layer_height = layer_height
        
    def generate_stl_from_layers(self, layer_images: List[Image.Image], output_filename: str = "pixel_art_model.stl"):
        triangles = []
        
        for layer_index, layer_img in enumerate(layer_images):
            layer_height = self.layer_height * (layer_index + 1)
            cubes = self._find_rectangles(layer_img)
            
            for cube in cubes:
                triangles.extend(self._create_cube_triangles(cube, layer_height))
        
        self._write_stl_file(triangles, output_filename)
        
        print(f"STL file generated: {output_filename}")
        print(f"Total triangles: {len(triangles)}")
        
        return output_filename
    
    def generate_single_layer_stl(self, layer_img: Image.Image, layer_index: int, output_filename: str) -> str:
        """为单个颜色层生成STL文件"""
        triangles = []
        layer_height = self.layer_height
        cubes = self._find_rectangles(layer_img)
        
        for cube in cubes:
            triangles.extend(self._create_cube_triangles(cube, layer_height))
        
        self._write_stl_file(triangles, output_filename)
        
        print(f"单色STL文件生成: {output_filename}")
        print(f"三角形数量: {len(triangles)}")
        
        return output_filename
    
    def generate_separate_stl_files(self, layer_images: List[Image.Image], base_filename: str) -> List[str]:
        """为每个颜色层生成单独的STL文件"""
        output_files = []
        base_name = base_filename.replace('.stl', '')
        
        for i, layer_img in enumerate(layer_images):
            output_filename = f"{base_name}_{i+1}.stl"
            self.generate_single_layer_stl(layer_img, i, output_filename)
            output_files.append(output_filename)
        
        return output_files
    
    def _find_rectangles(self, binary_image: Image.Image) -> List[Tuple[float, float, float, float]]:
        img_array = np.array(binary_image)
        height, width = img_array.shape
        visited = np.zeros_like(img_array, dtype=bool)
        rectangles = []
        
        for y in range(height):
            for x in range(width):
                if img_array[y, x] == 255 and not visited[y, x]:
                    rect = self._find_largest_rectangle(img_array, visited, x, y)
                    if rect:
                        rectangles.append(rect)
        
        return rectangles
    
    def _find_largest_rectangle(self, img_array: np.ndarray, visited: np.ndarray, start_x: int, start_y: int) -> Optional[Tuple[float, float, float, float]]:
        height, width = img_array.shape
        
        max_width = 0
        for x in range(start_x, width):
            if img_array[start_y, x] == 255 and not visited[start_y, x]:
                max_width += 1
            else:
                break
        
        if max_width == 0:
            return None
        
        max_height = 0
        for y in range(start_y, height):
            valid_row = True
            for x in range(start_x, start_x + max_width):
                if x >= width or img_array[y, x] != 255 or visited[y, x]:
                    valid_row = False
                    break
            
            if valid_row:
                max_height += 1
            else:
                break
        
        if max_height == 0:
            return None
        
        for y in range(start_y, start_y + max_height):
            for x in range(start_x, start_x + max_width):
                visited[y, x] = True
        
        x1 = start_x / self.pixels_per_mm
        y1 = start_y / self.pixels_per_mm
        x2 = (start_x + max_width) / self.pixels_per_mm
        y2 = (start_y + max_height) / self.pixels_per_mm
        
        return (x1, y1, x2, y2)
    
    def _create_cube_triangles(self, rect: Tuple[float, float, float, float], height: float) -> List[Tuple]:
        x1, y1, x2, y2 = rect
        z1 = 0.0
        z2 = height
        
        triangles = []
        
        triangles.extend([
            ((0, 0, 1), (x1, y1, z2), (x2, y1, z2), (x2, y2, z2)),
            ((0, 0, 1), (x1, y1, z2), (x2, y2, z2), (x1, y2, z2))
        ])
        
        triangles.extend([
            ((0, 0, -1), (x1, y1, z1), (x2, y2, z1), (x2, y1, z1)),
            ((0, 0, -1), (x1, y1, z1), (x1, y2, z1), (x2, y2, z1))
        ])
        
        triangles.extend([
            ((0, -1, 0), (x1, y1, z1), (x1, y1, z2), (x2, y1, z1)),
            ((0, -1, 0), (x2, y1, z1), (x1, y1, z2), (x2, y1, z2))
        ])
        
        triangles.extend([
            ((0, 1, 0), (x1, y2, z1), (x2, y2, z1), (x1, y2, z2)),
            ((0, 1, 0), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2))
        ])
        
        triangles.extend([
            ((-1, 0, 0), (x1, y1, z1), (x1, y2, z1), (x1, y1, z2)),
            ((-1, 0, 0), (x1, y2, z1), (x1, y2, z2), (x1, y1, z2))
        ])
        
        triangles.extend([
            ((1, 0, 0), (x2, y1, z1), (x2, y1, z2), (x2, y2, z1)),
            ((1, 0, 0), (x2, y2, z1), (x2, y1, z2), (x2, y2, z2))
        ])
        
        return triangles
    
    def _write_stl_file(self, triangles: List[Tuple], filename: str):
        with open(filename, 'w') as f:
            f.write(f"solid pixel_art_model\n")
            
            for triangle in triangles:
                normal, v1, v2, v3 = triangle
                
                f.write(f"  facet normal {normal[0]} {normal[1]} {normal[2]}\n")
                f.write(f"    outer loop\n")
                f.write(f"      vertex {v1[0]} {v1[1]} {v1[2]}\n")
                f.write(f"      vertex {v2[0]} {v2[1]} {v2[2]}\n")
                f.write(f"      vertex {v3[0]} {v3[1]} {v3[2]}\n")
                f.write(f"    endloop\n")
                f.write(f"  endfacet\n")
            
            f.write(f"endsolid pixel_art_model\n")


class PixelCore:
    
    def __init__(self):
        self.processor = ImageProcessor()
        self.quantizer = None
        self.stl_generator = None
        
    def process_image_to_stl(self, 
                           image_path: str,
                           output_filename: str = "pixel_art_model.stl",
                           brightness: float = 0.0,
                           contrast: float = 1.0,
                           enable_edges: bool = False,
                           enable_blur: bool = False,
                           blur_radius: int = 1,
                           enable_noise: bool = False,
                           noise_mean: float = 0,
                           noise_variance: float = 10,
                           enable_smoothing: bool = False,
                           smoothing_radius: int = 1,
                           n_colors: int = 8,
                           max_iterations: int = 50,
                           pixels_per_mm: float = 10.0,
                           layer_height: float = 0.4) -> List[str]:
        try:
            print("Loading image...")
            image = Image.open(image_path)
            
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            print("Processing image...")
            
            image = self.processor.adjust_brightness_contrast(image, brightness, contrast)
            
            if enable_edges:
                image = self.processor.find_edges(image)
                print("- Edge detection completed")
            
            if enable_blur:
                image = self.processor.blur_image(image, blur_radius)
                print(f"- Blur processing completed (radius: {blur_radius})")
            
            if enable_noise:
                image = self.processor.add_noise(image, noise_mean, noise_variance)
                print(f"- Noise added (mean: {noise_mean}, variance: {noise_variance})")
            
            print("Performing color quantization...")
            
            self.quantizer = ColorQuantizer(n_colors, max_iterations)
            quantized_image, layer_images = self.quantizer.quantize(image)
            
            quantized_filename = output_filename.replace('.stl', '_quantized.png')
            quantized_image.save(quantized_filename)
            print(f"Quantized image saved: {quantized_filename}")
            
            layer_dir = "layers"
            if not os.path.exists(layer_dir):
                os.makedirs(layer_dir)
            
            for i, layer_img in enumerate(layer_images):
                layer_filename = f"{layer_dir}/layer_{i:02d}.png"
                layer_img.save(layer_filename)
            print(f"Layer images saved to: {layer_dir}/")
            
            if enable_smoothing:
                print("Applying smoothing filter...")
                processed_layers = []
                for layer_img in layer_images:
                    rgb_layer = layer_img.convert('RGB')
                    smoothed = self.processor.smoothing_filter(rgb_layer, smoothing_radius)
                    processed_layers.append(smoothed.convert('L'))
                layer_images = processed_layers
                print(f"- Smoothing completed (radius: {smoothing_radius})")
            
            print("生成多个分离的STL文件...")
            
            self.stl_generator = STLGenerator(pixels_per_mm, layer_height)
            stl_files = self.stl_generator.generate_separate_stl_files(layer_images, output_filename)
            
            print(f"✅ 像素艺术3D模型生成成功!")
            print(f"📁 生成的STL文件: {', '.join(stl_files)}")
            print(f"📁 量化图像: {quantized_filename}")
            print(f"📁 图层图像: {layer_dir}/")
            print(f"🎨 颜色数量: {n_colors}")
            print(f"📏 像素密度: {pixels_per_mm} pixels/mm")
            print(f"📐 层高: {layer_height} mm")
            
            return stl_files
            
        except Exception as e:
            raise Exception(f"Processing failed: {str(e)}")


def main():
    processor = PixelCore()
    
    try:
        processor.process_image_to_stl(
            image_path="example.jpg",
            output_filename="pixel_art.stl",
            n_colors=6,
            pixels_per_mm=5.0,
            layer_height=0.6
        )
        
        processor.process_image_to_stl(
            image_path="example.jpg",
            output_filename="advanced_pixel_art.stl",
            brightness=10,
            contrast=1.2,
            enable_edges=True,
            enable_blur=True,
            blur_radius=2,
            enable_smoothing=True,
            smoothing_radius=2,
            n_colors=8,
            pixels_per_mm=8.0,
            layer_height=0.4
        )
        
    except Exception as e:
        print(f"❌ Error: {e}") 