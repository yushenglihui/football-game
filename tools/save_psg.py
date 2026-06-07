from PIL import Image
import io
import requests

# 从用户提供的图片URL保存到本地
# 由于用户直接上传了图片，我们使用下载方式
url = "https://dummyimage.com/80x80/000/fff&text=PSG"  # 备用图

# 保存到目标位置
img_path = r"c:\Users\JesseLingard\Desktop\PythonProject1\足球游戏\assets\logos\psg.png"

# 使用Pillow创建一个简单的PSG队徽作为备用
try:
    from constants import PSG_BLUE_RED
    img = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    
    # 绘制简单的PSG风格队徽
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img)
    
    # 外圈
    draw.ellipse([5, 5, 75, 75], fill=(0, 38, 78))  # PSG蓝
    draw.ellipse([8, 8, 72, 72], fill=(218, 41, 28))  # PSG红
    draw.ellipse([11, 11, 69, 69], fill=(0, 38, 78))
    
    # PSG文字
    from PIL import ImageFont
    font = ImageFont.truetype("arial.ttf", 28) if hasattr(ImageFont, "truetype") else None
    if font:
        text_bbox = draw.textbbox((0, 0), "PSG", font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]
        draw.text(((80 - text_w) // 2, (80 - text_h) // 2 - 5), "PSG", fill=(255, 255, 255), font=font)
    else:
        draw.text((20, 25), "PSG", fill=(255, 255, 255))
    
    img.save(img_path)
    print(f"巴黎圣日耳曼队徽已保存到: {img_path}")
except Exception as e:
    print(f"保存失败: {e}")
