import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from constants import TEAMS_DATA
from utils import load_team_logo, LOGOS_DIR

pygame.init()
screen = pygame.display.set_mode((100, 100))

print('=== 队徽加载验证 ===')
print()
found_count = 0
for i, team in enumerate(TEAMS_DATA, 1):
    logo = load_team_logo(team)
    status = '✅' if logo else '❌'
    print('%d. %-10s - %-12s %s' % (i, team['name'], team['logo'], status))
    if logo:
        found_count += 1

print()
print('已找到: %d/%d 支球队的队徽' % (found_count, len(TEAMS_DATA)))
print('完成度: %.1f%%' % (found_count/len(TEAMS_DATA)*100))

pygame.quit()
