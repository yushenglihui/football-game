"""
音效管理器模块
SoundManager 单例 — 合成音效 + BGM 管理
菜单 BGM 使用外部 MP3 文件，比赛 BGM 和音效使用波形合成
使用 array.array('h') + math.sin() 生成波形，无需 numpy
"""

import pygame
import math
import array
import random


class SoundManager:
    """音效管理器单例 — 合成音效和 BGM"""

    _instance = None

    # 音符频率表 (Hz) — 用于生成旋律
    NOTE_FREQS = {
        'C3': 131, 'D3': 147, 'Eb3': 156, 'E3': 165, 'F3': 175, 'G3': 196, 'A3': 220, 'Bb3': 233, 'B3': 247,
        'C4': 262, 'D4': 294, 'Eb4': 311, 'E4': 330, 'F4': 349, 'G4': 392, 'A4': 440, 'Bb4': 466, 'B4': 494,
        'C5': 523, 'D5': 587, 'Eb5': 622, 'E5': 659, 'F5': 698, 'G5': 784, 'A5': 880, 'Bb5': 932,
    }

    def __init__(self):
        self._enabled = True
        self._initialized = False
        self._sounds = {}        # name → pygame.mixer.Sound
        self._bgm_channel = None  # pygame.mixer.Channel for BGM
        self._sfx_channels = []   # pool of channels for SFX
        self._current_bgm = None
        self._bgm_volume = 0.5
        self._sfx_volume = 0.8
        self._master_volume = 0.7
        self._sfx_last_play = {}  # sound_name → timestamp (debounce)
        self._sfx_cooldown = 50   # ms minimum between same SFX

        # 尝试初始化 mixer
        self._init_mixer()
        if self._initialized:
            self._init_sounds()
            self._init_bgm()
            self._load_config_volumes()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ============================================================
    #  初始化
    # ============================================================

    def _init_mixer(self):
        """初始化 pygame.mixer — 多层回退以确保兼容性"""
        try:
            if not pygame.mixer.get_init():
                # 尝试特定参数初始化
                try:
                    pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                except pygame.error:
                    # 回退 1：使用默认参数
                    try:
                        pygame.mixer.init()
                    except pygame.error:
                        # 回退 2：降低采样率
                        try:
                            pygame.mixer.init(frequency=11025, size=-16, channels=1, buffer=1024)
                        except pygame.error:
                            raise
            # 预留 channel 0 给 BGM，channels 1-7 给 SFX
            self._bgm_channel = pygame.mixer.Channel(0)
            for i in range(1, 8):
                self._sfx_channels.append(pygame.mixer.Channel(i))
            self._initialized = True
        except pygame.error as e:
            print(f"[音效] 混音器初始化失败: {e}")
            self._initialized = False
            self._enabled = False

    # ============================================================
    #  波形合成
    # ============================================================

    def _generate_tone(self, frequency, duration, waveform='sine', decay=True,
                       volume=0.6):
        """生成单个音调 — 返回 pygame.mixer.Sound"""
        if not self._initialized:
            return None

        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples

        max_amplitude = int(32767 * volume)  # 16-bit signed

        for i in range(num_samples):
            t = i / sample_rate
            if waveform == 'sine':
                value = math.sin(2 * math.pi * frequency * t)
            elif waveform == 'square':
                value = 1.0 if math.sin(2 * math.pi * frequency * t) >= 0 else -1.0
            elif waveform == 'triangle':
                phase = (frequency * t) % 1.0
                value = 4.0 * abs(phase - 0.5) - 1.0
            elif waveform == 'sawtooth':
                phase = (frequency * t) % 1.0
                value = 2.0 * phase - 1.0
            else:
                value = math.sin(2 * math.pi * frequency * t)

            # 衰减包络
            if decay:
                envelope = max(0.0, 1.0 - t / duration)
                value *= envelope * envelope  # 二次衰减更自然

            samples[i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    def _generate_noise(self, duration, volume=0.4):
        """生成白噪声 — 用于碰撞/铲球音效"""
        if not self._initialized:
            return None

        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples

        max_amplitude = int(32767 * volume)

        for i in range(num_samples):
            t = i / sample_rate
            envelope = max(0.0, 1.0 - t / duration)
            envelope *= envelope
            value = random.uniform(-1.0, 1.0) * envelope
            samples[i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    def _generate_chord(self, frequencies, duration, volume=0.5):
        """混合多个频率生成和弦 — 用于进球庆祝"""
        if not self._initialized:
            return None

        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples

        max_amplitude = int(32767 * volume)
        n_freqs = len(frequencies)

        for i in range(num_samples):
            t = i / sample_rate
            value = 0.0
            for freq in frequencies:
                value += math.sin(2 * math.pi * freq * t) / n_freqs

            # 衰减
            envelope = max(0.0, 1.0 - t / duration)
            envelope *= envelope
            value *= envelope

            samples[i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    def _generate_melody(self, notes, duration_per_note, waveform='sine', volume=0.4):
        """生成旋律序列 — 返回拼接后的 Sound"""
        if not self._initialized:
            return None

        sample_rate = 22050
        note_samples = int(sample_rate * duration_per_note)
        total_samples = note_samples * len(notes)
        samples = array.array('h', [0]) * total_samples

        max_amplitude = int(32767 * volume)

        for note_idx, note_name in enumerate(notes):
            freq = self.NOTE_FREQS.get(note_name, 440)
            offset = note_idx * note_samples
            for i in range(note_samples):
                t = i / sample_rate
                # 音符间有短衰减
                envelope = max(0.0, 1.0 - t / (duration_per_note * 1.5))
                envelope = min(envelope, 1.0)
                if waveform == 'sine':
                    value = math.sin(2 * math.pi * freq * t) * envelope
                elif waveform == 'square':
                    value = (1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0) * envelope * 0.5
                else:
                    value = math.sin(2 * math.pi * freq * t) * envelope
                samples[offset + i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    def _generate_brass_stab(self, frequency, duration, volume=0.5):
        """生成铜管音色 — 基频 + 3次谐波 + 5次谐波，带慢起音"""
        if not self._initialized:
            return None

        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples

        max_amplitude = int(32767 * volume)

        for i in range(num_samples):
            t = i / sample_rate
            # 起音包络：0.08s 淡入，余下衰减
            attack = min(1.0, t / 0.08)
            release = max(0.0, 1.0 - max(0, t - 0.08) / (duration - 0.08))
            envelope = attack * release * release

            # 基频 + 3次 + 5次谐波
            value = (math.sin(2 * math.pi * frequency * t) * 1.0 +
                     math.sin(2 * math.pi * frequency * 3 * t) * 0.4 +
                     math.sin(2 * math.pi * frequency * 5 * t) * 0.15) / 1.55

            samples[i] = int(value * envelope * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    # ============================================================
    #  音效初始化
    # ============================================================

    def _init_sounds(self):
        """预生成所有事件音效并缓存"""
        sound_specs = {
            'shoot':       lambda: self._generate_shoot_sfx(),
            'save':        lambda: self._generate_tone(250, 0.18, 'sine', True, 0.45),
            'goal':        lambda: self._generate_chord([523, 659, 784, 1047], 0.6, 0.6),
            'tackle':      lambda: self._generate_noise(0.18, 0.35),
            'pickup':      lambda: self._generate_tone(1200, 0.08, 'sine', True, 0.4),
            'whistle':     lambda: self._generate_tone(800, 0.25, 'square', True, 0.5),
            'pass':        lambda: self._generate_tone(400, 0.08, 'sine', True, 0.35),
            'hit_post':    lambda: self._generate_tone(180, 0.15, 'triangle', True, 0.5),
            'menu_click':  lambda: self._generate_tone(880, 0.05, 'sine', True, 0.25),
            'crowd_cheer': lambda: self._generate_cheer(1.8, 0.35),
        }

        for name, generator in sound_specs.items():
            try:
                sound = generator()
                if sound is not None:
                    self._sounds[name] = sound
            except Exception as e:
                print(f"[音效] 加载 '{name}' 失败: {e}")

    def _generate_shoot_sfx(self):
        """生成击球音效 — 低频闷响 + 高频冲击，模拟真实踢球声"""
        if not self._initialized:
            return None

        sample_rate = 22050
        duration = 0.25
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples
        max_amplitude = int(32767 * 0.55)

        for i in range(num_samples):
            t = i / sample_rate
            # 快速起音 + 缓慢衰减
            attack = min(1.0, t / 0.015)  # 15ms 快速起音
            decay = max(0.0, 1.0 - t / duration) ** 2.5
            envelope = attack * decay

            # 低频闷响 (150Hz) + 中频冲击 (450Hz) + 高频细节 (1200Hz)
            low = math.sin(2 * math.pi * 150 * t) * 0.6
            mid = math.sin(2 * math.pi * 450 * t) * 0.3
            high = math.sin(2 * math.pi * 1200 * t) * 0.1 * max(0, 1 - t * 8)
            # 噪声成分
            noise = random.uniform(-0.15, 0.15) * max(0, 1 - t * 5)

            value = (low + mid + high + noise) * envelope
            samples[i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    def _generate_cheer(self, duration, volume=0.3):
        """生成人群欢呼声 — 模拟真实球场欢呼：由弱渐强→高潮→消退"""
        if not self._initialized:
            return None

        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        samples = array.array('h', [0]) * num_samples

        max_amplitude = int(32767 * volume)

        for i in range(num_samples):
            t = i / sample_rate
            # 欢呼包络：0.15s 渐入 → 持续 → 渐出
            fade_in = min(1.0, t / 0.15)
            fade_out = max(0.0, 1.0 - max(0, t - duration * 0.6) / (duration * 0.4))
            swell = 0.6 + 0.4 * math.sin(t * 2.5)  # 整体起伏
            envelope = fade_in * fade_out * swell

            # 层次噪声：多层不同频率的噪声模拟人群
            layer1 = random.uniform(-0.5, 0.5)  # 基底
            layer2 = random.uniform(-0.35, 0.35) * math.sin(t * 11)  # 中频脉动
            layer3 = random.uniform(-0.25, 0.25) * math.sin(t * 19)  # 细碎声
            layer4 = random.uniform(-0.15, 0.15) * math.sin(t * 7)   # 缓慢起伏

            # 模拟口哨声成分（高频正弦调制）
            whistle = math.sin(2 * math.pi * 2000 * t) * 0.08 * random.uniform(0, 1)

            noise = layer1 + layer2 + layer3 + layer4 + whistle
            value = noise * envelope
            samples[i] = int(value * max_amplitude)

        try:
            return pygame.mixer.Sound(buffer=samples)
        except pygame.error:
            return None

    # ============================================================
    #  BGM 生成
    # ============================================================

    def _init_bgm(self):
        """初始化 BGM — 菜单用欧冠主题曲，比赛用 love me again MP3"""
        import os
        from utils import get_base_path

        base = get_base_path()

        # 菜单 BGM: 尝试加载欧冠主题曲 MP3，失败则回退到合成旋律
        mp3_paths = [
            os.path.join(base, 'assets', 'audio', 'bgm_menu.mp3'),
            os.path.join(base, 'assets', 'bgm_menu.mp3'),
            os.path.join(base, 'assets', 'audio', '欧冠主题曲_爱给网_aigei_com.mp3'),
        ]
        loaded_mp3 = False
        for mp3_path in mp3_paths:
            if os.path.exists(mp3_path):
                try:
                    self._sounds['bgm_menu'] = pygame.mixer.Sound(mp3_path)
                    loaded_mp3 = True
                    break
                except pygame.error:
                    continue

        if not loaded_mp3:
            # 回退：合成的 D小调欧冠风格旋律
            menu_notes = [
                'D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'D4', 'A3',
                'F4', 'A4', 'C5', 'F5', 'C5', 'A4', 'F4', 'C4',
                'C4', 'E4', 'G4', 'C5', 'G4', 'E4', 'C4', 'G3',
                'D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'D5', 'A4',
            ]
            try:
                self._sounds['bgm_menu'] = self._generate_melody(
                    menu_notes, 0.28, 'triangle', 0.22)
            except Exception:
                self._sounds['bgm_menu'] = None

        # 比赛 BGM: 优先加载 love me again MP3
        match_mp3_paths = [
            os.path.join(base, 'assets', 'audio', 'bgm_match.mp3'),
            os.path.join(base, 'assets', 'bgm_match.mp3'),
            os.path.join(base, 'assets', 'audio', 'love me again.mp3'),
        ]
        loaded_match_mp3 = False
        for mp3_path in match_mp3_paths:
            if os.path.exists(mp3_path):
                try:
                    self._sounds['bgm_match'] = pygame.mixer.Sound(mp3_path)
                    loaded_match_mp3 = True
                    break
                except pygame.error:
                    continue

        if not loaded_match_mp3:
            # 回退：快节奏合成旋律
            match_notes = [
                'D4', 'D4', 'F4', 'D4', 'A4', 'D4', 'C5', 'D4',
                'D4', 'D4', 'F4', 'D4', 'Bb4', 'D4', 'A4', 'D4',
                'F4', 'F4', 'A4', 'F4', 'C5', 'F4', 'D5', 'F4',
                'G4', 'G4', 'Bb4', 'G4', 'D5', 'G4', 'F5', 'G4',
            ]
            try:
                self._sounds['bgm_match'] = self._generate_melody(
                    match_notes, 0.20, 'triangle', 0.16)
            except Exception:
                self._sounds['bgm_match'] = None

    def _load_config_volumes(self):
        """从 config.json 加载音量设置"""
        try:
            from config_manager import ConfigManager
            cfg = ConfigManager.get_instance()
            sound_cfg = cfg.get_sound_config()
            self._enabled = sound_cfg.get('enabled', True)
            master = sound_cfg.get('master_volume', 0.7)
            bgm = sound_cfg.get('bgm_volume', 0.45)
            sfx = sound_cfg.get('sfx_volume', 0.8)
            # 先设 master（不做 BGM 刷新），再设 bgm/sfx
            self._master_volume = max(0.0, min(1.0, master))
            self._bgm_volume = max(0.0, min(1.0, bgm))
            self._sfx_volume = max(0.0, min(1.0, sfx))
            # 刷新 BGM 通道音量
            if self._bgm_channel and self._bgm_channel.get_busy():
                self._bgm_channel.set_volume(self._bgm_volume * self._master_volume)
        except Exception as e:
            print(f"[音效] 加载音量配置失败: {e}")

    # ============================================================
    #  公共 API
    # ============================================================

    @property
    def enabled(self):
        return self._enabled and self._initialized

    @enabled.setter
    def enabled(self, value):
        self._enabled = value
        if not value:
            self.stop_bgm()

    def play(self, sound_name):
        """播放指定音效"""
        if not self.enabled:
            return
        if sound_name not in self._sounds:
            return

        # 防连点：相同音效间隔 > cooldown
        now = pygame.time.get_ticks()
        if sound_name in self._sfx_last_play:
            if now - self._sfx_last_play[sound_name] < self._sfx_cooldown:
                return
        self._sfx_last_play[sound_name] = now

        sound = self._sounds[sound_name]
        if sound is None:
            return
        sound.set_volume(self._sfx_volume * self._master_volume)

        # 寻找空闲 channel
        for ch in self._sfx_channels:
            if not ch.get_busy():
                ch.play(sound)
                return
        # 所有 channel 都忙，使用第一个 (覆盖最早的)
        self._sfx_channels[0].play(sound)

    def play_bgm(self, track_name):
        """播放 BGM (循环)"""
        if not self.enabled:
            return

        bgm_key = f'bgm_{track_name}'
        if bgm_key not in self._sounds:
            return

        if self._current_bgm == track_name and self._bgm_channel and self._bgm_channel.get_busy():
            return  # 已在播放相同 BGM

        sound = self._sounds[bgm_key]
        if sound is None:
            return

        if self._bgm_channel is None:
            return
        self._bgm_channel.stop()
        sound.set_volume(self._bgm_volume * self._master_volume)
        self._bgm_channel.play(sound, loops=-1)  # 无限循环
        self._current_bgm = track_name

    def stop_bgm(self):
        """停止 BGM"""
        if self._bgm_channel:
            self._bgm_channel.stop()
        self._current_bgm = None

    def set_bgm_volume(self, volume):
        """设置 BGM 音量 (0.0-1.0)"""
        self._bgm_volume = max(0.0, min(1.0, volume))
        if self._bgm_channel and self._bgm_channel.get_busy():
            self._bgm_channel.set_volume(self._bgm_volume * self._master_volume)

    def set_sfx_volume(self, volume):
        """设置音效音量 (0.0-1.0)"""
        self._sfx_volume = max(0.0, min(1.0, volume))

    def set_master_volume(self, volume):
        """设置主音量 (0.0-1.0)"""
        self._master_volume = max(0.0, min(1.0, volume))
        self.set_bgm_volume(self._bgm_volume)  # 刷新 BGM 音量

    # ============================================================
    #  公共音量属性（替代直接访问私有字段）
    # ============================================================

    @property
    def master_volume(self):
        return self._master_volume

    @property
    def bgm_volume(self):
        return self._bgm_volume

    @property
    def sfx_volume(self):
        return self._sfx_volume
