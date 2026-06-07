"""
队徽自动下载脚本
运行此脚本会自动从网上下载所有豪门球队的队徽图片
"""
import os
import urllib.request
import ssl

# 创建SSL上下文以避免证书问题
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# 队徽URL列表
LOGOS_URLS = {
    "chelsea": [
        "https://cdn.freebiesupply.com/images/large/2x/chelsea-fc-logo-png-transparent.png",
    ],
    "manutd": [
        "https://cdn.freebiesupply.com/images/large/2x/manchester-united-fc-logo-png-transparent.png",
    ],
    "liverpool": [
        "https://cdn.freebiesupply.com/images/large/2x/liverpool-fc-logo-png-transparent.png",
    ],
    "arsenal": [
        "https://cdn.freebiesupply.com/images/large/2x/arsenal-fc-logo-png-transparent.png",
    ],
    "mancity": [
        "https://cdn.freebiesupply.com/images/large/2x/manchester-city-fc-logo-png-transparent.png",
    ],
    "barcelona": [
        "https://cdn.freebiesupply.com/images/large/2x/fc-barcelona-logo-png-transparent.png",
    ],
    "realmadrid": [
        "https://cdn.freebiesupply.com/images/large/2x/real-madrid-cf-logo-png-transparent.png",
    ],
    "atletico": [
        "https://cdn.freebiesupply.com/images/large/2x/atletico-madrid-logo-png-transparent.png",
    ],
    "juventus": [
        "https://cdn.freebiesupply.com/images/large/2x/juventus-logo-png-transparent.png",
    ],
    "acmilan": [
        "https://cdn.freebiesupply.com/images/large/2x/ac-milan-logo-png-transparent.png",
    ],
    "inter": [
        "https://cdn.freebiesupply.com/images/large/2x/inter-milan-logo-png-transparent.png",
    ],
    "bayern": [
        "https://cdn.freebiesupply.com/images/large/2x/fc-bayern-munchen-logo-png-transparent.png",
    ],
    "dortmund": [
        "https://cdn.freebiesupply.com/images/large/2x/borussia-dortmund-logo-png-transparent.png",
    ],
    "psg": [
        "https://cdn.freebiesupply.com/images/large/2x/psg-paris-saint-germain-logo-png-transparent.png",
    ],
}

def download_logos():
    """下载所有队徽"""
    logos_dir = os.path.join(os.path.dirname(__file__), "assets", "logos")
    os.makedirs(logos_dir, exist_ok=True)
    
    print("[INFO] Starting logo download...")
    success_count = 0
    fail_count = 0
    
    for team_name, urls in LOGOS_URLS.items():
        output_path = os.path.join(logos_dir, f"{team_name}.png")
        
        if os.path.exists(output_path):
            print(f"[SKIP] {team_name} already exists")
            success_count += 1
            continue
        
        downloaded = False
        for url in urls:
            try:
                print(f"[DOWN] Downloading {team_name}...")
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, context=ssl_context, timeout=15) as response:
                    with open(output_path, 'wb') as f:
                        f.write(response.read())
                print(f"[ OK ] {team_name} downloaded successfully!")
                downloaded = True
                success_count += 1
                break
            except Exception as e:
                print(f"[ERR] Failed: {e}")
                continue
        
        if not downloaded:
            print(f"[FAIL] {team_name} download failed")
            fail_count += 1
    
    print(f"\n[SUMMARY] Success: {success_count}, Failed: {fail_count}")
    print(f"[INFO] Logos saved to: {os.path.abspath(logos_dir)}")

if __name__ == "__main__":
    download_logos()
