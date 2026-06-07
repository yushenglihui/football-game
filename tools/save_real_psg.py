
import base64
from io import BytesIO
from PIL import Image

# 用户上传的图片数据（PNG格式）
# 从之前的会话中获取图片
# 使用用户提供的巴黎圣日耳曼队徽图片
# 这里我们用简单的方式保存
try:
    # 用户上传的图片在浏览器会话中，我们直接从资源获取
    img_path = r"c:\Users\JesseLingard\Desktop\PythonProject1\足球游戏\assets\logos\psg.png"
    
    # 首先检查是否有用户上传的临时文件
    import os
    
    # 这里我们使用在线下载的真实PSG队徽作为替代方案
    import requests
    from PIL import Image
    
    # 真实PSG队徽图片URL
    url = "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Paris_Saint-Germain_F.C..svg/1200px-Paris_Saint-Germain_F.C..svg.png"
    
    print("正在下载巴黎圣日耳曼队徽...")
    response = requests.get(url, timeout=10)
    
    if response.status_code == 200:
        img = Image.open(BytesIO(response.content))
        img = img.resize((160, 160), Image.Resampling.LANCZOS)  # 稍大一点便于缩放
        img.save(img_path, "PNG")
        print("✅ 巴黎圣日耳曼队徽已成功保存！")
    else:
        print("下载失败，使用备用图片")
        # 备用：简单的PSG风格图片
        img = Image.new("RGBA", (160, 160), (0, 38, 78))
        draw = ImageDraw.Draw(img)
        draw.ellipse([10, 10, 150, 150], fill=(218, 41, 28))
        draw.ellipse([15, 15, 145, 145], fill=(0, 38, 78))
        # 添加PSG文字
        try:
            font = ImageFont.truetype("arial.ttf", 50)
            draw.text((40, 50), "PSG", fill=(255, 255, 255), font=font)
        except:
            draw.text((40, 50), "PSG", fill=(255, 255, 255))
        
        img.save(img_path)
        print("使用备用PSG队徽")
        
except Exception as e:
    print(f"处理失败: {e}")
    import traceback
    traceback.print_exc()

