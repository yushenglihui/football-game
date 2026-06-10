"""
滑块工具模块
提供菜单和设置页面共用的滑块音量计算与应用函数
"""

from sound_manager import SoundManager
from config_manager import ConfigManager


def slider_volume_from_pos(slider_rects, slider_name, mx):
    """根据鼠标 x 位置计算滑块音量 (0.0-1.0)

    Args:
        slider_rects: dict like {'master': rect, 'bgm': rect, 'sfx': rect}
        slider_name: 'master', 'bgm', or 'sfx'
        mx: mouse x position
    Returns:
        float volume (0.0-1.0), or None if slider_name not found
    """
    rect = slider_rects.get(slider_name)
    if rect is None:
        return None
    ratio = (mx - rect.x) / rect.width
    return max(0.0, min(1.0, ratio))


def apply_slider_volume(name, volume, sm=None):
    """应用滑块音量并持久化到配置

    Args:
        name: 'master', 'bgm', or 'sfx'
        volume: float (0.0-1.0)
        sm: SoundManager instance (created if None)
    """
    if sm is None:
        sm = SoundManager.get_instance()
    cfg = ConfigManager.get_instance()

    if name == 'bgm':
        sm.set_bgm_volume(volume)
        cfg.set('sound.bgm_volume', volume)
    elif name == 'sfx':
        sm.set_sfx_volume(volume)
        cfg.set('sound.sfx_volume', volume)
    elif name == 'master':
        sm.set_master_volume(volume)
        cfg.set('sound.master_volume', volume)
