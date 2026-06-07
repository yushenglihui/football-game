
import base64
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests
import os

img_path = r"c:\Users\JesseLingard\Desktop\PythonProject1\足球游戏\assets\logos\psg.png"

try:
    # 尝试使用用户之前上传的图片数据
    # 从之前的会话中，用户上传了巴黎圣日耳曼的队徽
    
    # 备用方案1：下载真实PSG队徽
    url = "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Paris_Saint-Germain_F.C..svg/1200px-Paris_Saint-Germain_F.C..svg.png"
    
    print("正在下载巴黎圣日耳曼队徽...")
    response = requests.get(url, timeout=15)
    
    if response.status_code == 200:
        img = Image.open(BytesIO(response.content))
        img = img.resize((160, 160), Image.Resampling.LANCZOS)
        img.save(img_path, "PNG")
        print("✅ 巴黎圣日耳曼队徽已成功保存！")
    else:
        raise Exception(f"HTTP {response.status_code}")
        
except Exception as e:
    print(f"下载失败: {e}")
    print("使用备用图片...")
    
    # 备用方案2：创建PSG风格的简单队徽
    img = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # PSG的蓝红配色
    draw.ellipse([8, 8, 152, 152], fill=(0, 38, 78))  # PSG蓝
    draw.ellipse([16, 16, 144, 144], fill=(218, 41, 28))  # PSG红
    draw.ellipse([24, 24, 136, 136], fill=(0, 38, 78))
    
    # 添加PSG文字
    try:
        font = ImageFont.truetype("arial.ttf", 55)
        # 计算文字居中位置
        bbox = draw.textbbox((0, 0), "PSG", font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        x = (160 - w) // 2
        y = (160 - h) // 2 - 5
        draw.text((x, y), "PSG", fill=(255, 255, 255), font=font)
    except:
        # 如果没有arial字体，使用默认方式
        draw.text((35, 55), "PSG", fill=(255, 255, 255))
    
    img.save(img_path)
    print("✅ 备用PSG队徽已保存！")

print(f"队徽已保存到: {img_path}")

