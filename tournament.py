"""
锦标赛管理器模块
8队单淘汰赛，含对阵表生成、AI比赛模拟、晋级管理
"""

import random
import math
from constants import TEAMS_DATA


class TournamentManager:
    """锦标赛管理器 — 8队单淘汰赛"""

    def __init__(self, game, player_team_idx=None, player_team_name="玩家"):
        self.game = game
        self.round = 0          # 0=八强, 1=四强, 2=决赛
        self.teams = []         # 8支参赛球队
        self.bracket = []       # 每轮的对阵 [(team1_idx, team2_idx), ...]
        self.match_results = [] # 所有比赛结果记录
        self.player_team_idx = None  # 玩家控制的是 self.teams 中的索引
        self.winner = None
        self.champion_team = None
        self._generate_bracket(player_team_idx, player_team_name)

    def _generate_bracket(self, player_team_idx, player_team_name):
        """生成8强对阵表"""
        num_teams = len(TEAMS_DATA)
        if num_teams == 0:
            # 无球队数据时使用默认虚拟球队
            self.teams = [
                {"name": player_team_name, "short": "P1", "color": self.game.color_left, "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
                {"name": "红队", "short": "RED", "color": (231, 76, 60), "attributes": {"speed": 78, "shoot": 72, "pass": 68, "dribble": 70, "stamina": 78, "defense": 62}},
                {"name": "黄队", "short": "YLW", "color": (241, 196, 15), "attributes": {"speed": 85, "shoot": 68, "pass": 65, "dribble": 72, "stamina": 75, "defense": 55}},
                {"name": "绿队", "short": "GRN", "color": (46, 204, 113), "attributes": {"speed": 75, "shoot": 65, "pass": 72, "dribble": 68, "stamina": 82, "defense": 65}},
                {"name": "紫队", "short": "PUR", "color": (155, 89, 182), "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
                {"name": "橙队", "short": "ORG", "color": (230, 126, 34), "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
                {"name": "白队", "short": "WHT", "color": (236, 240, 241), "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
                {"name": "黑队", "short": "BLK", "color": (52, 73, 94), "attributes": {"speed": 80, "shoot": 70, "pass": 70, "dribble": 70, "stamina": 80, "defense": 60}},
            ]
            self.player_team_idx = 0
        else:
            # 从 TEAMS_DATA 中随机选7支 + 玩家队
            all_indices = list(range(num_teams))
            if player_team_idx is not None and player_team_idx in all_indices:
                all_indices.remove(player_team_idx)
            else:
                player_team_idx = random.choice(all_indices)
                all_indices.remove(player_team_idx)

            # 随机选7支
            chosen = random.sample(all_indices, min(7, len(all_indices)))
            # 打乱后把玩家队放在第一位
            random.shuffle(chosen)
            final_indices = [player_team_idx] + chosen
            # 再打乱一次确保随机分布
            random.shuffle(final_indices)

            self.teams = []
            for idx in final_indices:
                team = dict(TEAMS_DATA[idx])
                team['_source_idx'] = idx  # 保留原始索引用于队徽查找
                self.teams.append(team)
            self.player_team_idx = final_indices.index(player_team_idx)

        # 生成首轮对阵 (0 vs 1, 2 vs 3, 4 vs 5, 6 vs 7)
        self._build_round_matches()

    def _build_round_matches(self):
        """根据当前轮次构建对阵"""
        if self.round == 0:
            pairs = [(0, 1), (2, 3), (4, 5), (6, 7)]
        elif self.round == 1:
            # 四强：从上一轮结果中找晋级者
            survivors = self._get_survivors()
            pairs = [(survivors[0], survivors[1]), (survivors[2], survivors[3])]
        elif self.round == 2:
            survivors = self._get_survivors()
            pairs = [(survivors[0], survivors[1])]
        else:
            pairs = []
        self.bracket = pairs

    def _get_survivors(self):
        """获取晋级到当前轮次的球队索引（在 self.teams 中的索引）"""
        # 从 match_results 中收集胜者
        winners = set()
        for result in self.match_results:
            if result['round'] == self.round - 1:
                winners.add(result['winner_idx'])
        return sorted(winners)

    def get_player_match(self):
        """获取玩家当前需要打的比赛，返回 (my_idx, opponent_idx, opponent_team)"""
        for t1, t2 in self.bracket:
            if t1 == self.player_team_idx:
                return t1, t2, self.teams[t2]
            if t2 == self.player_team_idx:
                return t2, t1, self.teams[t1]
        return None

    def is_player_match_next(self):
        """玩家是否还有下一场比赛要打"""
        return self.get_player_match() is not None

    def record_player_result(self, player_goals, opponent_goals):
        """记录玩家比赛结果"""
        match = self.get_player_match()
        if match is None:
            return
        my_idx, opp_idx, opp_team = match
        winner_idx = my_idx if player_goals > opponent_goals else opp_idx
        self.match_results.append({
            'round': self.round,
            'team1_idx': my_idx,
            'team2_idx': opp_idx,
            'team1_goals': player_goals,
            'team2_goals': opponent_goals,
            'winner_idx': winner_idx,
        })
        # 模拟其他场次
        self._simulate_ai_matches()
        # 晋级
        self.round += 1
        if self.round <= 2:
            self._build_round_matches()
        else:
            self._determine_champion()

    def _simulate_ai_matches(self):
        """模拟非玩家参与的场次"""
        for t1, t2 in self.bracket:
            # 跳过玩家的比赛（已记录）
            if t1 == self.player_team_idx or t2 == self.player_team_idx:
                continue
            # 模拟比赛结果
            winner_idx, g1, g2 = self._simulate_match(t1, t2)
            self.match_results.append({
                'round': self.round,
                'team1_idx': t1,
                'team2_idx': t2,
                'team1_goals': g1,
                'team2_goals': g2,
                'winner_idx': winner_idx,
            })

    def _simulate_match(self, idx1, idx2):
        """模拟两支球队的比赛，返回 (winner_idx, goals1, goals2)"""
        team1 = self.teams[idx1]
        team2 = self.teams[idx2]
        attr1 = team1.get('attributes', {})
        attr2 = team2.get('attributes', {})

        # 计算综合战力
        power1 = sum(attr1.values()) if attr1 else 480
        power2 = sum(attr2.values()) if attr2 else 480

        # 加权随机：属性高的胜率更高，但保留冷门可能
        total = power1 + power2
        if total <= 0:
            p1_win = 0.5
        else:
            p1_win = 0.3 + 0.4 * (power1 / total)  # 范围约 0.3 ~ 0.7

        # 随机结果
        if random.random() < p1_win:
            winner = idx1
            # 进球数基于进攻属性
            g1 = random.randint(1, max(1, int(attr1.get('shoot', 70) / 20)))
            g2 = random.randint(0, max(0, int(attr2.get('shoot', 70) / 25)))
        else:
            winner = idx2
            g2 = random.randint(1, max(1, int(attr2.get('shoot', 70) / 20)))
            g1 = random.randint(0, max(0, int(attr1.get('shoot', 70) / 25)))

        return winner, g1, g2

    def _determine_champion(self):
        """决出冠军"""
        final_results = [r for r in self.match_results if r['round'] == 2]
        if final_results:
            self.winner = final_results[0]['winner_idx']
            self.champion_team = self.teams[self.winner]

    def _simulate_remaining(self):
        """玩家被淘汰后，自动模拟剩余所有轮次直到决出冠军"""
        while self.round <= 2 and not self.is_finished():
            self._simulate_ai_matches()
            self.round += 1
            if self.round <= 2:
                self._build_round_matches()
            else:
                self._determine_champion()

    def is_finished(self):
        """锦标赛是否已结束"""
        return self.winner is not None

    def get_match_status_text(self):
        """获取当前轮次的中文描述"""
        texts = {0: "1/4 决赛", 1: "半决赛", 2: "决赛"}
        return texts.get(self.round, "比赛结束")

    def get_team_logo_idx(self, team_idx):
        """获取球队队徽在 game.team_logos 中的索引"""
        team = self.teams[team_idx]
        source_idx = team.get('_source_idx')
        if source_idx is not None:
            return source_idx
        return None
