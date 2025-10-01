"""
free_invaders_clone.py
A Space Invaders style game using Pygame.

Requirements:
    pip install pygame

Run:
    python free_invaders_clone.py
"""

import pygame
import random
import sys

# ---------- Settings ----------
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

PLAYER_SPEED = 5
PLAYER_LIVES = 3
BULLET_SPEED = -8
ENEMY_BULLET_SPEED = 4

ENEMIES_PER_ROW = 10
ENEMY_ROWS = 4
ENEMY_X_GAP = 48
ENEMY_Y_GAP = 44
ENEMY_START_X = 80
ENEMY_START_Y = 80

ENEMY_MOVE_X = 10   # horizontal step
ENEMY_MOVE_Y = 18   # drop when reversing
ENEMY_BASE_DELAY = 600  # milliseconds between enemy "steps" (faster at higher levels)

# ---------- Colors ----------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (100, 255, 100)
RED = (255, 90, 90)
YELLOW = (255, 230, 120)
BLUE = (120, 180, 255)


# ---------- Sprites ----------
class Player(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((50, 24), pygame.SRCALPHA)
        pygame.draw.polygon(self.image, GREEN, [(0,24),(25,0),(50,24)])  # triangular ship
        pygame.draw.rect(self.image, (20, 140, 20), (18, 18, 14, 6))
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = PLAYER_SPEED
        self.lives = PLAYER_LIVES
        self.can_shoot = True
        self.shoot_cooldown = 300  # ms
        self._last_shot = 0

    def update(self, keys, dt):
        # horizontal movement
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += self.speed

        # keep inside screen
        self.rect.left = max(self.rect.left, 0)
        self.rect.right = min(self.rect.right, SCREEN_WIDTH)

    def try_shoot(self, now):
        if now - self._last_shot >= self.shoot_cooldown:
            self._last_shot = now
            return True
        return False


class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, dy, color=YELLOW):
        super().__init__()
        self.image = pygame.Surface((6, 12), pygame.SRCALPHA)
        pygame.draw.rect(self.image, color, (0, 0, 6, 12))
        self.rect = self.image.get_rect(center=(x, y))
        self.dy = dy

    def update(self, dt):
        self.rect.y += self.dy
        if self.rect.bottom < 0 or self.rect.top > SCREEN_HEIGHT:
            self.kill()


class Enemy(pygame.sprite.Sprite):
    COLORS = [(255, 120, 120), (255, 180, 120), (255, 255, 140), (180, 255, 180)]
    def __init__(self, row, col, x, y):
        super().__init__()
        self.row = row
        self.col = col
        self.image = pygame.Surface((36, 28), pygame.SRCALPHA)
        color = Enemy.COLORS[row % len(Enemy.COLORS)]
        # simple alien shape
        pygame.draw.rect(self.image, color, (4, 6, 28, 14))
        pygame.draw.circle(self.image, color, (9, 10), 6)
        pygame.draw.circle(self.image, color, (27, 10), 6)
        pygame.draw.rect(self.image, (0,0,0), (10, 18, 16, 4))
        self.rect = self.image.get_rect(topleft=(x, y))


# ---------- Game ----------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Free Invaders - Clone")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20)
        self.big_font = pygame.font.SysFont("consolas", 48)

        self.reset()

    def reset(self):
        self.all_sprites = pygame.sprite.Group()
        self.player_group = pygame.sprite.Group()
        self.player_bullets = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()

        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)
        self.player_group.add(self.player)
        self.all_sprites.add(self.player)

        self.score = 0
        self.level = 1
        self.enemy_direction = 1  # 1 right, -1 left
        self.enemy_step_timer = 0
        self.enemy_delay = max(120, ENEMY_BASE_DELAY - (self.level - 1) * 60)
        self.enemy_move_x = ENEMY_MOVE_X
        self.enemy_move_y = ENEMY_MOVE_Y
        self.populate_enemies()
        self.game_over = False
        self.paused = False
        self.last_enemy_shot = 0
        self.enemy_shot_interval = 800  # ms

    def populate_enemies(self):
        # create grid
        for row in range(ENEMY_ROWS):
            for col in range(ENEMIES_PER_ROW):
                x = ENEMY_START_X + col * ENEMY_X_GAP
                y = ENEMY_START_Y + row * ENEMY_Y_GAP
                e = Enemy(row, col, x, y)
                self.enemies.add(e)
                self.all_sprites.add(e)

    def enemy_step(self):
        # check edges
        leftmost = min(e.rect.left for e in self.enemies)
        rightmost = max(e.rect.right for e in self.enemies)
        reverse = False
        if rightmost + self.enemy_move_x * self.enemy_direction > SCREEN_WIDTH - 10:
            reverse = True
        if leftmost + self.enemy_move_x * self.enemy_direction < 10:
            reverse = True

        if reverse:
            # reverse direction and drop
            self.enemy_direction *= -1
            for e in self.enemies:
                e.rect.y += self.enemy_move_y
                # if any enemy reaches bottom -> player loses
                if e.rect.bottom >= self.player.rect.top - 10:
                    self.game_over = True
        else:
            for e in self.enemies:
                e.rect.x += self.enemy_move_x * self.enemy_direction

    def enemy_shoot_random(self, now):
        # let a random bottom-most enemy shoot occasionally
        if now - self.last_enemy_shot < self.enemy_shot_interval:
            return
        if len(self.enemies) == 0:
            return
        # pick a random column, find bottom-most enemy in that column
        cols = {}
        for e in self.enemies:
            cols.setdefault(e.col, []).append(e)
        choice_col = random.choice(list(cols.keys()))
        bottom = max(cols[choice_col], key=lambda en: en.rect.y)
        # spawn bullet
        b = Bullet(bottom.rect.centerx, bottom.rect.bottom + 6, ENEMY_BULLET_SPEED, color=BLUE)
        self.enemy_bullets.add(b)
        self.all_sprites.add(b)
        # next time
        self.last_enemy_shot = now
        # make interval slightly random
        self.enemy_shot_interval = random.randint(600, 1400)

    def handle_collisions(self):
        # player bullets hit enemies
        hits = pygame.sprite.groupcollide(self.enemies, self.player_bullets, True, True)
        for e in hits:
            self.score += 10
        # enemy bullets hit player
        if pygame.sprite.spritecollideany(self.player, self.enemy_bullets):
            # remove first colliding bullet
            coll = pygame.sprite.spritecollide(self.player, self.enemy_bullets, True)
            self.player.lives -= 1
            if self.player.lives <= 0:
                self.game_over = True

        # enemies collide with player (rare)
        if pygame.sprite.spritecollideany(self.player, self.enemies):
            self.game_over = True

    def next_level(self):
        self.level += 1
        # speed up enemy step by decreasing delay
        self.enemy_delay = max(120, ENEMY_BASE_DELAY - (self.level - 1) * 70)
        # slightly increase movement distance
        self.enemy_move_x = ENEMY_MOVE_X + (self.level - 1) * 2
        # repopulate
        self.populate_enemies()

    def draw_ui(self):
        # score and lives
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        level_surf = self.font.render(f"Level: {self.level}", True, WHITE)
        lives_surf = self.font.render(f"Lives: {self.player.lives}", True, WHITE)
        self.screen.blit(score_surf, (10, 8))
        self.screen.blit(level_surf, (SCREEN_WIDTH // 2 - 40, 8))
        self.screen.blit(lives_surf, (SCREEN_WIDTH - 120, 8))

    def run(self):
        step_accumulator = 0  # ms
        running = True
        while running:
            dt = self.clock.tick(FPS)
            step_accumulator += dt
            now = pygame.time.get_ticks()

            # --- Events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_p:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r and self.game_over:
                        # restart game
                        self.reset()

            if self.game_over or self.paused:
                # draw paused / game over state
                self.screen.fill(BLACK)
                if self.game_over:
                    txt = self.big_font.render("GAME OVER", True, RED)
                    info = self.font.render("Press R to restart or ESC to quit", True, WHITE)
                    self.screen.blit(txt, txt.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 20)))
                    self.screen.blit(info, info.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30)))
                    # show final score
                    score_txt = self.font.render(f"Final Score: {self.score}", True, WHITE)
                    self.screen.blit(score_txt, score_txt.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 70)))
                else:
                    txt = self.big_font.render("PAUSED", True, YELLOW)
                    self.screen.blit(txt, txt.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2)))
                pygame.display.flip()
                continue

            # --- Input
            keys = pygame.key.get_pressed()
            self.player.update(keys, dt)

            # shooting
            if (keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]):
                if self.player.try_shoot(now):
                    b = Bullet(self.player.rect.centerx, self.player.rect.top - 8, BULLET_SPEED)
                    self.player_bullets.add(b)
                    self.all_sprites.add(b)

            # enemy automatic stepping by timer
            if step_accumulator >= self.enemy_delay:
                self.enemy_step()
                step_accumulator = 0

            # enemy shooting
            self.enemy_shoot_random(now)

            # update bullets and other sprites
            self.player_bullets.update(dt)
            self.enemy_bullets.update(dt)
            # enemies and player don't need per-frame update here except coll checks

            # collisions
            self.handle_collisions()

            # if all enemies killed -> next level
            if len(self.enemies) == 0:
                # clear bullets
                for b in self.player_bullets:
                    b.kill()
                for b in self.enemy_bullets:
                    b.kill()
                self.next_level()

            # --- Draw
            self.screen.fill(BLACK)
            self.all_sprites.draw(self.screen)
            self.player_bullets.draw(self.screen)
            self.enemy_bullets.draw(self.screen)
            # some overlays
            self.draw_ui()

            # small bottom line
            pygame.draw.line(self.screen, (50,50,50), (0, SCREEN_HEIGHT-60), (SCREEN_WIDTH, SCREEN_HEIGHT-60))

            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
