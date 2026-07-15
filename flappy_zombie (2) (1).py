import tkinter as tk

import random
import math

# ── Constants ──────────────────────────────────────────────────────────────────
W, H = 480, 640
FPS = 60
GRAVITY = 0.45
FLAP_FORCE = -8.5
PIPE_SPEED = 3.2
PIPE_GAP = 160
PIPE_INTERVAL = 90   # frames
GROUND_H = 80

# ── Zombie Color Palette ───────────────────────────────────────────────────────
C = {
    "sky_top":    "#0A1A05",
    "sky_mid":    "#0F2B0A",
    "sky_bot":    "#1A3A0F",
    "moon":       "#C8D88A",
    "moon_glow":  "#8FA840",
    "ground":     "#1A1200",
    "ground_top": "#2D2200",
    "grass":      "#1F3A05",
    "pipe":       "#2A4A10",
    "pipe_dark":  "#1A3008",
    "pipe_light": "#3D6A18",
    "pipe_cap":   "#3A5A14",
    "zombie_body":"#6BBF3A",
    "zombie_dark":"#4A8A22",
    "zombie_eye": "#FF2200",
    "zombie_eye2":"#FF6600",
    "blood":      "#8B0000",
    "text_green": "#7FFF00",
    "text_red":   "#FF3300",
    "text_dim":   "#3A5A1A",
    "splat":      "#6B0000",
    "bone":       "#D4C89A",
    "fog":        "#0D1F08",
    "score_bg":   "#0A1505",
    "star":       "#AAFFAA",
}

class Particle:
    def __init__(self, x, y, vx, vy, color, life, size=3):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = color
        self.life = self.max_life = life
        self.size = size

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2
        self.life -= 1
        return self.life > 0

class FlappyZombie:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("☠ FLAPPY ZOMBIE ☠")
        self.root.configure(bg="#000000")
        self.root.resizable(False, False)
        self.root.geometry(f"{W}x{H}")
        self.root.update_idletasks()
        sx = (self.root.winfo_screenwidth()  // 2) - W // 2
        sy = (self.root.winfo_screenheight() // 2) - H // 2
        self.root.geometry(f"{W}x{H}+{sx}+{sy}")

        self.canvas = tk.Canvas(self.root, width=W, height=H,
                                bg="#0A1A05", highlightthickness=0)
        self.canvas.pack()

        self._init_game()
        self._bind_keys()
        self._precompute_bg()
        self._loop()

    # ── Init ───────────────────────────────────────────────────────────────────
    def _init_game(self):
        self.state = "menu"   # menu | playing | dead
        self.bird_y  = H // 2 - 40
        self.bird_vy = 0
        self.bird_x  = 110
        self.bird_angle = 0
        self.pipes   = []
        self.particles = []
        self.score   = 0
        self.best    = getattr(self, "best", 0)
        self.frame   = 0
        self.wing_phase = 0
        self.ground_x = 0
        self.stars   = [(random.randint(0, W), random.randint(0, H//2),
                          random.random()) for _ in range(60)]
        self.blood_splatters = []
        self.shake_frames = 0
        self.shake_dx = self.shake_dy = 0

    def _precompute_bg(self):
        # Static background items
        self.bg_trees = []
        for _ in range(12):
            x = random.randint(0, W)
            h = random.randint(40, 100)
            self.bg_trees.append((x, H - GROUND_H - h, h))

        self.grave_stones = []
        for _ in range(7):
            x = random.randint(20, W-20)
            self.grave_stones.append(x)

    def _bind_keys(self):
        self.root.bind("<space>",        self._flap)
        self.root.bind("<Button-1>",     self._flap)
        self.root.bind("<Up>",           self._flap)
        self.root.bind("<Return>",       self._flap)

    # ── Flap ───────────────────────────────────────────────────────────────────
    def _flap(self, event=None):
        if self.state == "menu":
            self.state = "playing"
            return
        if self.state == "dead":
            self._init_game()
            self.state = "playing"
            return
        if self.state == "playing":
            self.bird_vy = FLAP_FORCE
            # Wing flap particles
            for _ in range(5):
                self.particles.append(Particle(
                    self.bird_x - 5, self.bird_y + 5,
                    random.uniform(-2, 0.5), random.uniform(-1, 1),
                    C["zombie_body"], random.randint(8, 15), 2
                ))

    # ── Game Loop ──────────────────────────────────────────────────────────────
    def _loop(self):
        if self.state == "playing":
            self._update()
        self._draw()
        self.root.after(1000 // FPS, self._loop)

    def _update(self):
        self.frame += 1
        self.wing_phase += 0.3
        self.ground_x = (self.ground_x - PIPE_SPEED) % W

        # Bird physics
        self.bird_vy += GRAVITY
        self.bird_vy  = min(self.bird_vy, 12)
        self.bird_y  += self.bird_vy
        self.bird_angle = max(-30, min(90, self.bird_vy * 6))

        # Spawn pipes
        if self.frame % PIPE_INTERVAL == 0:
            gap_y = random.randint(120, H - GROUND_H - PIPE_GAP - 60)
            self.pipes.append({"x": W + 10, "gap_y": gap_y, "scored": False})

        # Move pipes
        for p in self.pipes:
            p["x"] -= PIPE_SPEED
            if not p["scored"] and p["x"] + 52 < self.bird_x:
                p["scored"] = True
                self.score += 1
                if self.score > self.best:
                    self.best = self.score
                # Score particles
                for _ in range(12):
                    self.particles.append(Particle(
                        self.bird_x, self.bird_y,
                        random.uniform(-3, 3), random.uniform(-4, -1),
                        C["text_green"], random.randint(20, 35), 3
                    ))

        self.pipes = [p for p in self.pipes if p["x"] > -80]

        # Particles
        self.particles = [p for p in self.particles if p.update()]

        # Shake decay
        if self.shake_frames > 0:
            self.shake_frames -= 1
            self.shake_dx = random.randint(-4, 4)
            self.shake_dy = random.randint(-3, 3)
        else:
            self.shake_dx = self.shake_dy = 0

        # Collision
        if self._collide():
            self._die()

    def _collide(self):
        bx, by = self.bird_x, self.bird_y
        br = 14  # bird radius

        # Ground / ceiling
        if by + br >= H - GROUND_H or by - br <= 0:
            return True

        # Pipes
        for p in self.pipes:
            px, gapY = p["x"], p["gap_y"]
            pw = 52
            if bx + br > px and bx - br < px + pw:
                if by - br < gapY or by + br > gapY + PIPE_GAP:
                    return True
        return False

    def _die(self):
        self.state = "dead"
        self.shake_frames = 20
        # Blood splatter
        for _ in range(30):
            self.particles.append(Particle(
                self.bird_x, self.bird_y,
                random.uniform(-5, 5), random.uniform(-7, 2),
                C["blood"], random.randint(25, 45), random.randint(2, 5)
            ))
        self.blood_splatters.append((self.bird_x, self.bird_y))

    # ── Draw ───────────────────────────────────────────────────────────────────
    def _draw(self):
        c = self.canvas
        c.delete("all")

        ox, oy = self.shake_dx, self.shake_dy

        # ── Sky gradient (simulated with rectangles) ──────────────────────────
        layers = [
            (0,        H//4,     "#0A1A05"),
            (H//4,     H//2,     "#0F2208"),
            (H//2,     H*3//4,   "#142D0A"),
            (H*3//4,   H-GROUND_H, "#1A380F"),
        ]
        for y1, y2, col in layers:
            c.create_rectangle(ox, oy+y1, ox+W, oy+y2, fill=col, outline="")

        # ── Stars / fireflies ─────────────────────────────────────────────────
        t = self.frame * 0.05
        for sx, sy, phase in self.stars:
            alpha = 0.5 + 0.5 * math.sin(t + phase * 10)
            size = 1 + alpha
            bright = int(100 + 155 * alpha)
            col = f"#{bright:02X}ff{bright:02X}"
            # Simplify: alternate dim/bright
            col = C["star"] if math.sin(t + phase * 10) > 0 else C["text_dim"]
            c.create_oval(ox+sx-size, oy+sy-size, ox+sx+size, oy+sy+size,
                          fill=col, outline="")

        # ── Moon ─────────────────────────────────────────────────────────────
        mx, my = W - 70, 55
        # Glow
        for r in range(35, 20, -3):
            alpha_hex = format(int(255 * (35-r)/15 * 0.3), '02X')
            c.create_oval(ox+mx-r, oy+my-r, ox+mx+r, oy+my+r,
                          fill="#8FA840", outline="", stipple="gray25")
        c.create_oval(ox+mx-22, oy+my-22, ox+mx+22, oy+my+22,
                      fill=C["moon"], outline="#AABB60", width=1)
        # Moon craters
        for cxo, cyo, cr in [(-7,-6,4),(5,3,3),(-2,7,2)]:
            c.create_oval(ox+mx+cxo-cr, oy+my+cyo-cr,
                          ox+mx+cxo+cr, oy+my+cyo+cr,
                          fill="#B0C070", outline="")

        # ── Background dead trees ─────────────────────────────────────────────
        for tx, ty, th in self.bg_trees:
            # Trunk
            c.create_line(ox+tx, oy+ty+th, ox+tx, oy+ty,
                          fill="#0F1A05", width=4)
            # Branches
            c.create_line(ox+tx, oy+ty+th//3, ox+tx-15, oy+ty+th//3-20,
                          fill="#0F1A05", width=2)
            c.create_line(ox+tx, oy+ty+th//2, ox+tx+12, oy+ty+th//2-15,
                          fill="#0F1A05", width=2)
            c.create_line(ox+tx, oy+ty+10, ox+tx-10, oy+ty-8,
                          fill="#0F1A05", width=2)
            c.create_line(ox+tx, oy+ty+10, ox+tx+8, oy+ty-5,
                          fill="#0F1A05", width=2)

        # ── Fog strips ────────────────────────────────────────────────────────
        fog_y = H - GROUND_H - 40
        for i in range(4):
            c.create_rectangle(ox, oy+fog_y+i*8, ox+W, oy+fog_y+i*8+6,
                               fill="#0A1A05", outline="", stipple="gray25")

        # ── Pipes (zombie walls / flesh barriers) ─────────────────────────────
        for p in self.pipes:
            self._draw_pipe(c, ox, oy, p)

        # ── Ground ───────────────────────────────────────────────────────────
        # Dirt
        c.create_rectangle(ox, oy+H-GROUND_H, ox+W, oy+H,
                           fill=C["ground"], outline="")
        # Grass strip
        c.create_rectangle(ox, oy+H-GROUND_H, ox+W, oy+H-GROUND_H+10,
                           fill=C["grass"], outline="")

        # Gravestones
        for gx in self.grave_stones:
            gy = H - GROUND_H
            # Stone
            c.create_rectangle(ox+gx-8, oy+gy-28, ox+gx+8, oy+gy,
                               fill="#1A1A1A", outline="#333333", width=1)
            c.create_arc(ox+gx-8, oy+gy-38, ox+gx+8, oy+gy-18,
                        start=0, extent=180, fill="#1A1A1A", outline="#333333")
            # RIP text
            c.create_text(ox+gx, oy+gy-14, text="RIP",
                         font=("Courier New", 5, "bold"), fill="#333333")

        # Scrolling ground texture
        for i in range(-1, W//20 + 2):
            gx_pos = (i * 20 + int(self.ground_x)) % W
            c.create_line(ox+gx_pos, oy+H-GROUND_H+3,
                         ox+gx_pos, oy+H-GROUND_H+8,
                         fill="#2A3A00", width=2)

        # ── Blood splatters ───────────────────────────────────────────────────
        for bsx, bsy in self.blood_splatters[-3:]:
            for _ in range(8):
                angle = random.random() * math.pi * 2
                r = random.randint(5, 20)
                ex = bsx + math.cos(angle) * r
                ey = bsy + math.sin(angle) * r
                size = random.randint(2, 6)
                c.create_oval(ox+ex-size, oy+ey-size,
                             ox+ex+size, oy+ey+size,
                             fill=C["splat"], outline="")

        # ── Particles ─────────────────────────────────────────────────────────
        for p in self.particles:
            alpha = p.life / p.max_life
            s = max(1, int(p.size * alpha))
            c.create_oval(ox+p.x-s, oy+p.y-s, ox+p.x+s, oy+p.y+s,
                         fill=p.color, outline="")

        # ── Bird (Zombie) ─────────────────────────────────────────────────────
        if self.state != "dead" or self.shake_frames > 0:
            self._draw_bird(c, ox, oy)

        # ── HUD ───────────────────────────────────────────────────────────────
        self._draw_hud(c)

        # ── Overlay screens ───────────────────────────────────────────────────
        if self.state == "menu":
            self._draw_menu(c)
        elif self.state == "dead":
            self._draw_gameover(c)

    def _draw_pipe(self, c, ox, oy, p):
        px, gapY = p["x"], p["gap_y"]
        pw = 52

        # ── Top pipe (stalactite / bone spikes) ───────────────────────────────
        # Main pipe body
        c.create_rectangle(ox+px, oy+0, ox+px+pw, oy+gapY,
                           fill=C["pipe_dark"], outline="")
        # Pipe shading
        c.create_rectangle(ox+px, oy+0, ox+px+6, oy+gapY,
                           fill=C["pipe_light"], outline="")
        c.create_rectangle(ox+px+pw-6, oy+0, ox+px+pw, oy+gapY,
                           fill="#152508", outline="")
        # Striped texture
        for i in range(0, gapY, 20):
            c.create_line(ox+px, oy+i, ox+px+pw, oy+i,
                         fill="#223810", width=1)
        # Cap
        c.create_rectangle(ox+px-6, oy+gapY-18, ox+px+pw+6, oy+gapY,
                           fill=C["pipe_cap"], outline="#2A4A10", width=1)
        # Bone spikes at bottom of top pipe
        for spike_i in range(4):
            sx = px + 6 + spike_i * 12
            c.create_polygon(
                ox+sx, oy+gapY+2,
                ox+sx+5, oy+gapY+14,
                ox+sx+10, oy+gapY+2,
                fill=C["bone"], outline="#AAA070", width=1)
        # Biohazard glow on pipe edge
        c.create_rectangle(ox+px, oy+gapY-3, ox+px+pw, oy+gapY,
                           fill="#3AFF00", outline="")

        # ── Bottom pipe ───────────────────────────────────────────────────────
        bot_top = gapY + PIPE_GAP
        c.create_rectangle(ox+px, oy+bot_top, ox+px+pw, oy+H-GROUND_H,
                           fill=C["pipe_dark"], outline="")
        c.create_rectangle(ox+px, oy+bot_top, ox+px+6, oy+H-GROUND_H,
                           fill=C["pipe_light"], outline="")
        c.create_rectangle(ox+px+pw-6, oy+bot_top, ox+px+pw, oy+H-GROUND_H,
                           fill="#152508", outline="")
        for i in range(bot_top, H, 20):
            c.create_line(ox+px, oy+i, ox+px+pw, oy+i,
                         fill="#223810", width=1)
        # Cap
        c.create_rectangle(ox+px-6, oy+bot_top, ox+px+pw+6, oy+bot_top+18,
                           fill=C["pipe_cap"], outline="#2A4A10", width=1)
        # Bone spikes at top of bottom pipe
        for spike_i in range(4):
            sx = px + 6 + spike_i * 12
            c.create_polygon(
                ox+sx, oy+bot_top-2,
                ox+sx+5, oy+bot_top-14,
                ox+sx+10, oy+bot_top-2,
                fill=C["bone"], outline="#AAA070", width=1)
        c.create_rectangle(ox+px, oy+bot_top, ox+px+pw, oy+bot_top+3,
                           fill="#3AFF00", outline="")

    def _draw_bird(self, c, ox, oy):
        bx, by = self.bird_x, self.bird_y

        # Wing flap angle
        wing_offset = int(math.sin(self.wing_phase) * 9)
        # Tilt body slightly based on velocity
        tilt = max(-25, min(35, int(self.bird_vy * 3)))

        # ── Shadow ────────────────────────────────────────────
        c.create_oval(ox+bx-13, oy+by+14, ox+bx+13, oy+by+19,
                     fill="#050F03", outline="", stipple="gray50")

        # ── Skeleton Wing (bone structure) ────────────────────
        # Wing base bone
        wx1 = bx - 10
        wy1 = by + 2
        wx2 = bx - 28
        wy2 = by - 4 + wing_offset
        wx3 = bx - 32
        wy3 = by + 10 + wing_offset
        wx4 = bx - 14
        wy4 = by + 8

        # Wing membrane (tattered)
        c.create_polygon(
            ox+wx1, oy+wy1,
            ox+wx2, oy+wy2,
            ox+wx2-4, oy+wy2+5,
            ox+wx3, oy+wy3,
            ox+wx3+3, oy+wy3+4,
            ox+wx4, oy+wy4,
            fill="#1A1A10", outline=C["bone"], width=1
        )
        # Wing finger bones (3 rays)
        for i, (ex, ey) in enumerate([
            (wx2,    wy2),
            (wx2-2,  wy2+8+wing_offset//2),
            (wx3+2,  wy3),
        ]):
            c.create_line(ox+wx1, oy+wy1, ox+ex, oy+ey,
                         fill=C["bone"], width=2)
            # Knuckle joint dot
            c.create_oval(ox+ex-2, oy+ey-2, ox+ex+2, oy+ey+2,
                         fill=C["bone"], outline="")

        # ── Skull Body ────────────────────────────────────────
        # Cranium (rounded top of skull)
        c.create_oval(ox+bx-15, oy+by-15, ox+bx+14, oy+by+8,
                     fill="#D4C89A", outline="#B0A870", width=2)

        # Cheekbones / jaw area (slightly wider lower half)
        c.create_oval(ox+bx-14, oy+by-4, ox+bx+13, oy+by+14,
                     fill="#C8BC88", outline="#B0A870", width=1)

        # Skull crack lines
        c.create_line(ox+bx-3, oy+by-15, ox+bx-1, oy+by-8,
                     ox+bx+3, oy+by-6,
                     fill="#8A7A50", width=1)
        c.create_line(ox+bx+5, oy+by-14, ox+bx+4, oy+by-9,
                     fill="#8A7A50", width=1)

        # ── Eye Sockets (hollow black holes) ──────────────────
        # Left eye socket
        c.create_oval(ox+bx-11, oy+by-12, ox+bx-2, oy+by-4,
                     fill="#0A0A05", outline="#6A5A30", width=1)
        # Right eye socket
        c.create_oval(ox+bx+1, oy+by-12, ox+bx+10, oy+by-4,
                     fill="#0A0A05", outline="#6A5A30", width=1)

        # Glowing red pupils inside sockets
        c.create_oval(ox+bx-9, oy+by-10, ox+bx-4, oy+by-6,
                     fill=C["zombie_eye"], outline="")
        c.create_oval(ox+bx+3, oy+by-10, ox+bx+8,  oy+by-6,
                     fill=C["zombie_eye"], outline="")
        # Eye glow dots (bright center)
        c.create_oval(ox+bx-8, oy+by-9, ox+bx-5, oy+by-7,
                     fill="#FF6633", outline="")
        c.create_oval(ox+bx+4, oy+by-9, ox+bx+7,  oy+by-7,
                     fill="#FF6633", outline="")

        # ── Nose Cavity ───────────────────────────────────────
        c.create_polygon(
            ox+bx-1, oy+by-4,
            ox+bx-4, oy+by+1,
            ox+bx+2, oy+by+1,
            fill="#0A0A05", outline="#6A5A30", width=1
        )

        # ── Skull Beak (bone beak) ────────────────────────────
        # Upper beak bone
        c.create_polygon(
            ox+bx+10, oy+by-2,
            ox+bx+24, oy+by-4,
            ox+bx+22, oy+by+1,
            ox+bx+11, oy+by+2,
            fill="#C8BC88", outline="#8A7A50", width=1
        )
        # Lower beak bone
        c.create_polygon(
            ox+bx+11, oy+by+3,
            ox+bx+22, oy+by+2,
            ox+bx+20, oy+by+7,
            ox+bx+10, oy+by+6,
            fill="#B8AC78", outline="#8A7A50", width=1
        )
        # Beak joint line
        c.create_line(ox+bx+11, oy+by+2, ox+bx+22, oy+by+1,
                     fill="#6A5A30", width=1)

        # ── Jaw / Teeth ───────────────────────────────────────
        # Jaw bone outline
        c.create_arc(ox+bx-12, oy+by+2, ox+bx+10, oy+by+18,
                    start=200, extent=-160,
                    style="arc", outline="#8A7A50", width=2)

        # Teeth row (top)
        for i, tx in enumerate([-8, -4, 0, 4]):
            # Tooth
            c.create_polygon(
                ox+bx+tx,   oy+by+6,
                ox+bx+tx+1, oy+by+2,
                ox+bx+tx+3, oy+by+2,
                ox+bx+tx+4, oy+by+6,
                fill=C["bone"], outline="#8A7A50", width=1
            )

        # ── Spine nubs (tiny vertebrae on body) ───────────────
        for i, sy in enumerate([by+6, by+9, by+12]):
            c.create_oval(ox+bx-3, oy+sy-2, ox+bx+3, oy+sy+2,
                         fill="#C0B480", outline="#8A7A50", width=1)

        # ── Worried brow when falling ─────────────────────────
        if self.bird_vy > 4:
            c.create_line(ox+bx-11, oy+by-14, ox+bx-4, oy+by-13,
                         fill="#6A5A30", width=2)
            c.create_line(ox+bx+1,  oy+by-14, ox+bx+8,  oy+by-13,
                         fill="#6A5A30", width=2)

    def _draw_hud(self, c):
        if self.state == "playing" or self.state == "dead":
            # Score
            c.create_text(W//2+2, 52, text=str(self.score),
                         font=("Courier New", 38, "bold"),
                         fill="#000000")
            c.create_text(W//2, 50, text=str(self.score),
                         font=("Courier New", 38, "bold"),
                         fill=C["text_green"])
            # Best
            c.create_text(W//2, 88,
                         text=f"BEST: {self.best}",
                         font=("Courier New", 11),
                         fill=C["text_dim"])

    def _draw_menu(self, c):
        # Dark overlay
        c.create_rectangle(0, 0, W, H, fill="#000000", outline="", stipple="gray25")

        # Title blood drip effect
        for i, ch in enumerate("☠ FLAPPY ☠"):
            xi = W//2 - 120 + i * 27
            # Drip
            drip_len = random.randint(5, 20)
            c.create_line(xi, 170, xi, 170+drip_len,
                         fill=C["blood"], width=2)

        # Title
        c.create_text(W//2+3, 143, text="☠ FLAPPY ☠",
                     font=("Courier New", 30, "bold"), fill="#000000")
        c.create_text(W//2, 140, text="☠ FLAPPY ☠",
                     font=("Courier New", 30, "bold"), fill=C["text_green"])

        c.create_text(W//2+2, 192, text="Z O M B I E",
                     font=("Courier New", 22, "bold"), fill="#000000")
        c.create_text(W//2, 190, text="Z O M B I E",
                     font=("Courier New", 22, "bold"), fill=C["zombie_eye"])

        # Animated pulse ring
        r = 30 + int(math.sin(self.frame * 0.1) * 8)
        c.create_oval(W//2-r, H//2-r, W//2+r, H//2+r,
                     outline=C["text_green"], width=2)

        c.create_text(W//2, H//2,
                     text="PRESS SPACE\nOR TAP TO PLAY",
                     font=("Courier New", 14, "bold"),
                     fill=C["text_green"], justify="center")

        # Flavor text
        c.create_text(W//2, H//2+90,
                     text="Survive the zombie apocalypse!\nAvoid the bone barriers!",
                     font=("Courier New", 10),
                     fill=C["text_dim"], justify="center")

        # Best score
        if self.best > 0:
            c.create_text(W//2, H//2+150,
                         text=f"🏆  BEST: {self.best}",
                         font=("Courier New", 13, "bold"),
                         fill=C["zombie_eye2"])

        # Bottom instructions
        c.create_text(W//2, H-30,
                     text="↑ SPACE / CLICK to flap",
                     font=("Courier New", 9),
                     fill=C["text_dim"])

    def _draw_gameover(self, c):
        # Overlay
        c.create_rectangle(0, 0, W, H, fill="#000000", outline="", stipple="gray50")

        # Game Over panel
        c.create_rectangle(W//2-160, H//2-140, W//2+160, H//2+140,
                           fill="#0A1005", outline=C["blood"], width=3)
        # Inner border
        c.create_rectangle(W//2-154, H//2-134, W//2+154, H//2+134,
                           fill="", outline="#1A2A0A", width=1)

        # Title
        c.create_text(W//2+3, H//2-103, text="YOU DIED",
                     font=("Courier New", 28, "bold"), fill="#000000")
        c.create_text(W//2, H//2-105, text="YOU DIED",
                     font=("Courier New", 28, "bold"), fill=C["text_red"])

        # Skull
        c.create_text(W//2, H//2-62, text="☠",
                     font=("Courier New", 36), fill=C["blood"])

        # Score
        c.create_text(W//2, H//2-18,
                     text=f"SCORE",
                     font=("Courier New", 11), fill=C["text_dim"])
        c.create_text(W//2, H//2+14,
                     text=str(self.score),
                     font=("Courier New", 36, "bold"), fill=C["text_green"])

        # Best
        medal = "🥇" if self.score == self.best and self.score > 0 else ""
        c.create_text(W//2, H//2+58,
                     text=f"BEST  {self.best}  {medal}",
                     font=("Courier New", 13), fill=C["zombie_eye2"])

        # New best flash
        if self.score > 0 and self.score == self.best:
            flash = "#7FFF00" if self.frame % 20 < 10 else C["zombie_eye"]
            c.create_text(W//2, H//2+82, text="★ NEW RECORD ★",
                         font=("Courier New", 11, "bold"), fill=flash)

        # Restart prompt
        pulse = "#7FFF00" if self.frame % 30 < 15 else "#3A6A1A"
        c.create_text(W//2, H//2+118,
                     text="SPACE / TAP TO RISE AGAIN",
                     font=("Courier New", 11, "bold"), fill=pulse)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    FlappyZombie().run()
