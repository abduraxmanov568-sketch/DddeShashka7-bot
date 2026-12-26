"""Shahmat va rus shashkasi qoidalari hamda bot. Kataklar 0..63, 0 = a8."""
import random, time

def inside(r, c): return 0 <= r < 8 and 0 <= c < 8
DIAG = ((-1,-1),(-1,1),(1,-1),(1,1))
ORTH = ((-1,0),(1,0),(0,-1),(0,1))
KNIGHT = ((-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1))

class Chess:
    """Oq = katta harf, qora = kichik harf."""
    def __init__(self):
        self.b = list("rnbqkbnr" + "p"*8 + "."*32 + "P"*8 + "RNBQKBNR")
        self.turn, self.castle, self.ep, self.half = "w", "KQkq", None, 0
        self.hist = {}
        self._remember()

    def clone(self):
        g = Chess.__new__(Chess)
        g.b, g.turn, g.castle, g.ep, g.half, g.hist = self.b[:], self.turn, self.castle, self.ep, self.half, self.hist
        return g

    def _key(self): return ("".join(self.b), self.turn, self.castle, self.ep)
    def _remember(self):
        k = self._key(); self.hist[k] = self.hist.get(k, 0) + 1

    @staticmethod
    def color(p): return None if p == "." else ("w" if p.isupper() else "b")

    def attacked(self, sq, by):
        r, c = divmod(sq, 8); b = self.b
        up = (lambda x: x.upper()) if by == "w" else (lambda x: x)
        pr = r + (1 if by == "w" else -1)
        for dc in (-1, 1):
            if inside(pr, c+dc) and b[pr*8+c+dc] == up("p"): return True
        for steps, pc in ((KNIGHT, up("n")), (DIAG+ORTH, up("k"))):
            for dr, dc in steps:
                if inside(r+dr, c+dc) and b[(r+dr)*8+c+dc] == pc: return True
        for dirs, pcs in ((DIAG, (up("b"), up("q"))), (ORTH, (up("r"), up("q")))):
            for dr, dc in dirs:
                y, x = r+dr, c+dc
                while inside(y, x):
                    p = b[y*8+x]
                    if p != ".":
                        if p in pcs: return True
                        break
                    y += dr; x += dc
        return False

    def in_check(self, side):
        return self.attacked(self.b.index("K" if side == "w" else "k"), "b" if side == "w" else "w")

    def _pseudo(self):
        b, me = self.b, self.turn
        for s in range(64):
            p = b[s]
            if self.color(p) != me: continue
            r, c = divmod(s, 8); t = p.lower()
            if t == "p":
                d = -1 if me == "w" else 1
                def add(to):
                    if to // 8 in (0, 7):
                        for pr in "qrbn": yield (s, to, pr)
                    else: yield (s, to, None)
                if b[s+8*d] == ".":
                    yield from add(s+8*d)
                    if r == (6 if me == "w" else 1) and b[s+16*d] == ".": yield (s, s+16*d, None)
                for dc in (-1, 1):
                    if inside(r+d, c+dc):
                        to = (r+d)*8+c+dc
                        if self.color(b[to]) not in (None, me) or to == self.ep: yield from add(to)
            elif t in "nk":
                for dr, dc in (KNIGHT if t == "n" else DIAG+ORTH):
                    if inside(r+dr, c+dc):
                        to = (r+dr)*8+c+dc
                        if self.color(b[to]) != me: yield (s, to, None)
                if t == "k": yield from self._castles(s)
            else:
                for dr, dc in {"b": DIAG, "r": ORTH, "q": DIAG+ORTH}[t]:
                    y, x = r+dr, c+dc
                    while inside(y, x):
                        col = self.color(b[y*8+x])
                        if col == me: break
                        yield (s, y*8+x, None)
                        if col: break
                        y += dr; x += dc

    def _castles(self, s):
        me = self.turn; opp = "b" if me == "w" else "w"
        home = 60 if me == "w" else 4
        if s != home or self.attacked(home, opp): return
        rook = "R" if me == "w" else "r"
        k, q = ("K", "Q") if me == "w" else ("k", "q")
        b = self.b
        if k in self.castle and b[home+3] == rook and b[home+1] == b[home+2] == "." and not self.attacked(home+1, opp):
            yield (s, home+2, None)
        if q in self.castle and b[home-4] == rook and b[home-1] == b[home-2] == b[home-3] == "." and not self.attacked(home-1, opp):
            yield (s, home-2, None)

    def _apply(self, m):
        s, t, promo = m; b = self.b; p = b[s]; me = self.turn
        capture = b[t] != "."
        if p.lower() == "p" and t == self.ep:
            b[t + (8 if me == "w" else -8)] = "."; capture = True
        b[t], b[s] = p, "."
        if promo: b[t] = promo.upper() if me == "w" else promo
        if p.lower() == "k" and abs(t-s) == 2:
            rf, rt = (s+3, s+1) if t > s else (s-4, s-1)
            b[rt], b[rf] = b[rf], "."
        self.ep = (s+t)//2 if p.lower() == "p" and abs(t-s) == 16 else None
        for sq, flags in ((60,"KQ"), (4,"kq"), (63,"K"), (56,"Q"), (7,"k"), (0,"q")):
            if sq in (s, t):
                for f in flags: self.castle = self.castle.replace(f, "")
        self.half = 0 if capture or p.lower() == "p" else self.half + 1
        self.turn = "b" if me == "w" else "w"

    def moves(self):
        out = []
        for m in self._pseudo():
            g = self.clone(); g._apply(m)
            if not g.in_check(self.turn): out.append(m)
        return out

    def push(self, m):
        self._apply(m)
        if self.half == 0: self.hist = {}
        else: self.hist = dict(self.hist)
        self._remember()

    def result(self):
        """None yoki (g'olib 'w'/'b'/None, sabab)."""
        if not self.moves():
            if self.in_check(self.turn): return ("b" if self.turn == "w" else "w", "Mot")
            return (None, "Pat: durang")
        if self.half >= 100: return (None, "50 yurish qoidasi: durang")
        if self.hist.get(self._key(), 0) >= 3: return (None, "Uch marta takrorlanish: durang")
        rest = [p.lower() for p in self.b if p not in ".Kk"]
        if not rest or rest in (["n"], ["b"]): return (None, "Mot qilishga dona yetarli emas: durang")
        return None

    @staticmethod
    def info(m): return {"path": [m[0], m[1]], "promo": m[2]}
    def check_square(self):
        return self.b.index("K" if self.turn == "w" else "k") if self.in_check(self.turn) else None

    VAL = {"p":100, "n":320, "b":330, "r":500, "q":900, "k":0}
    def evaluate(self):
        score = 0
        for s, p in enumerate(self.b):
            if p == ".": continue
            t = p.lower(); r, c = divmod(s, 8)
            center = 6 - int(abs(r-3.5) + abs(c-3.5))
            v = self.VAL[t]
            if t in "nb": v += center*7
            elif t == "p": v += ((6-r) if p == "P" else (r-1))*8 + (center*4 if 1 < c < 6 else 0)
            elif t == "q": v += center*2
            elif t == "k":
                v += -center*8 if sum(x.lower() in "qrbn" for x in self.b if x != ".") > 6 else center*8
            score += v if p.isupper() else -v
        return score if self.turn == "w" else -score

    def order(self, m):
        v = self.VAL.get(self.b[m[1]].lower(), 0)
        return (10*v - self.VAL[self.b[m[0]].lower()] if v else 0) + (900 if m[2] == "q" else 0)
    def noisy(self, m): return self.b[m[1]] != "." or m[2] == "q"

class Checkers:
    """Rus shashkasi. w/b = oddiy, W/B = damka."""
    def __init__(self):
        self.b = ["."]*64
        for s in range(64):
            r, c = divmod(s, 8)
            if (r+c) % 2: self.b[s] = "b" if r < 3 else ("w" if r > 4 else ".")
        self.turn, self.quiet = "w", 0

    def clone(self):
        g = Checkers.__new__(Checkers)
        g.b, g.turn, g.quiet = self.b[:], self.turn, self.quiet
        return g

    def _jumps(self, s, king, path, cap, out):
        r, c = divmod(s, 8); found = False
        for dr, dc in DIAG:
            y, x = r+dr, c+dc
            if king:
                while inside(y, x) and self.b[y*8+x] == ".": y += dr; x += dc
            if not inside(y, x): continue
            v = y*8+x
            if self.b[v] == "." or self.b[v].lower() == self.turn or v in cap: continue
            y += dr; x += dc
            lands = []
            while inside(y, x) and self.b[y*8+x] == ".":
                lands.append(y*8+x)
                if not king: break
                y += dr; x += dc
            if not lands: continue
            found = True
            crown = lambda t: king or t//8 == (0 if self.turn == "w" else 7)
            if king:  # urishni davom ettirish mumkin bo'lgan katakka to'xtash shart
                more = [t for t in lands if self._can_jump(t, True, cap + [v])]
                lands = more or lands
            for t in lands:
                self._jumps(t, crown(t), path + [t], cap + [v], out)
        if not found and cap: out.append((tuple(path), tuple(cap)))

    def _can_jump(self, s, king, cap):
        r, c = divmod(s, 8)
        for dr, dc in DIAG:
            y, x = r+dr, c+dc
            if king:
                while inside(y, x) and self.b[y*8+x] == ".": y += dr; x += dc
            if not inside(y, x): continue
            v = y*8+x
            if self.b[v] == "." or self.b[v].lower() == self.turn or v in cap: continue
            if inside(y+dr, x+dc) and self.b[(y+dr)*8+x+dc] == ".": return True
        return False

    def moves(self):
        jumps, quiet = [], []
        for s in range(64):
            p = self.b[s]
            if p.lower() != self.turn: continue
            king = p.isupper()
            self.b[s] = "."          # yurayotgan dona o'z joyini bo'shatadi
            self._jumps(s, king, [s], [], jumps)
            self.b[s] = p
            if jumps: continue
            r, c = divmod(s, 8)
            fwd = -1 if self.turn == "w" else 1
            for dr, dc in DIAG:
                if not king and dr != fwd: continue
                y, x = r+dr, c+dc
                while inside(y, x) and self.b[y*8+x] == ".":
                    quiet.append(((s, y*8+x), ()))
                    if not king: break
                    y += dr; x += dc
        return jumps or quiet

    def push(self, m):
        path, cap = m; s, t = path[0], path[-1]
        p = self.b[s]; self.b[s] = "."
        last = 0 if self.turn == "w" else 7
        if any(q//8 == last for q in path[1:]): p = p.upper()
        self.b[t] = p
        for v in cap: self.b[v] = "."
        self.quiet = self.quiet + 1 if p.isupper() and not cap else 0
        self.turn = "b" if self.turn == "w" else "w"

    _apply = push

    def result(self):
        if not self.moves(): return ("b" if self.turn == "w" else "w", "Yurish qolmadi")
        if self.quiet >= 30: return (None, "Damkalar 15 yurishdan urishsiz yurdi: durang")
        return None

    @staticmethod
    def info(m): return {"path": list(m[0]), "promo": None}
    def check_square(self): return None

    def evaluate(self):
        score = 0
        for s, p in enumerate(self.b):
            if p == ".": continue
            r, c = divmod(s, 8)
            if p.isupper(): v = 300 + (6 - int(abs(r-3.5)+abs(c-3.5)))*4
            else:
                v = 100 + ((7-r) if p == "w" else r)*5 + (4 if 1 < c < 6 else 0)
                if r == (7 if p == "w" else 0): v += 12
            score += v if p.lower() == "w" else -v
        return score if self.turn == "w" else -score

    def order(self, m): return len(m[1])*10
    def noisy(self, m): return bool(m[1])

MATE = 100000
class _Timeout(Exception): pass

def _search(g, depth, a, b, deadline, ply):
    if time.time() > deadline: raise _Timeout
    moves = g.moves()
    if not moves:
        if isinstance(g, Chess) and not g.in_check(g.turn): return 0
        return -MATE + ply
    quiescent = depth <= 0
    if quiescent:
        noisy = [m for m in moves if g.noisy(m)]
        # shashkada urish majburiy, shuning uchun "tinch turish" mumkin emas
        if not (isinstance(g, Checkers) and noisy):
            stand = g.evaluate()
            if stand >= b: return b
            a = max(a, stand)
        if ply > 14: return g.evaluate()
        moves = noisy
    moves.sort(key=g.order, reverse=True)
    for m in moves:
        h = g.clone(); h._apply(m)
        v = -_search(h, depth-1, -b, -a, deadline, ply+1)
        if v >= b: return b
        a = max(a, v)
    return a

LEVELS = {1: (1, 0.5, 90), 2: (3, 1.5, 15), 3: (8, 3.0, 0)}  # chuqurlik, soniya, tasodif

def best_move(g, level=2):
    max_depth, seconds, noise = LEVELS[level]
    moves = g.moves()
    if len(moves) <= 1: return moves[0] if moves else None
    random.shuffle(moves)
    moves.sort(key=g.order, reverse=True)
    best, deadline = moves[0], time.time() + seconds
    try:
        for depth in range(1, max_depth+1):
            scored = []
            top = -MATE*2
            for m in moves:
                h = g.clone(); h.push(m)
                if isinstance(h, Chess) and h.hist.get(h._key(), 0) >= 3: v = 0
                else: v = -_search(h, depth-1, -MATE*2, -(top - noise - 1), deadline, 1)
                top = max(top, v)
                scored.append((v, m))
            scored.sort(key=lambda x: x[0], reverse=True)
            moves = [m for _, m in scored]
            best = random.choice([m for v, m in scored if v >= top - noise])
    except _Timeout:
        pass
    return best

# ---------- SERVER ----------
import hashlib, hmac, json, os, secrets, signal, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qsl

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(os.path.join(HERE, ".env")):
    for line in open(os.path.join(HERE, ".env"), encoding="utf-8"):
        if "=" in line and not line.startswith("#"):
            k, v = line.strip().split("=", 1); os.environ.setdefault(k, v)

TOKEN = os.environ.get("BOT_TOKEN", "")
URL = (os.environ.get("WEBAPP_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
PORT = int(os.environ.get("PORT", 8080))
BOT_NAME = ""
GAMES = {"chess": Chess, "checkers": Checkers}
rooms, lock = {}, threading.RLock()

# ---------- O'yinchilar darajasi ----------
ADMIN = os.environ.get("ADMIN_ID", "").strip()
DB = os.path.join(HERE, "players.json")
players, loaded, dirty = {}, threading.Event(), threading.Event()
backup_id = None          # admin chatidagi pin qilingan zaxira xabari
FRESH, GONE = 5, 90      # qidiruvda "tirik" hisoblanish va o'yindan chiqib ketish (soniya)
MIN_PLIES = 10            # juda qisqa o'yin uchun ball berilmaydi

def level_of(points): return 1 + points // 100

def register(uid, name):
    with lock:
        p = players.get(uid)
        if not p:
            players[uid] = {"n": name, "p": 0, "w": 0, "l": 0, "d": 0}; dirty.set()
        elif p["n"] != name:
            p["n"] = name; dirty.set()

def verify(init_data):
    """Telegram initData imzosini tekshiradi. To'g'ri bo'lsa (id, ism)."""
    if not TOKEN or not init_data: return None
    d = dict(parse_qsl(init_data))
    sign = d.pop("hash", "")
    check = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(hmac.new(key, check.encode(), hashlib.sha256).hexdigest(), sign): return None
    user = json.loads(d.get("user", "{}"))
    return (str(user["id"]), str(user.get("first_name") or "O'yinchi")[:24]) if "id" in user else None

def top(uid):
    with lock:
        order = sorted(players.items(), key=lambda x: (-x[1]["p"], -x[1]["w"], x[1]["n"].lower()))
        row = lambda i, k, p: {"rank": i, "name": p["n"], "level": level_of(p["p"]), "points": p["p"],
                               "wins": p["w"], "me": k == uid}
        rows = [row(i, k, p) for i, (k, p) in enumerate(order, 1)]
        return {"top": rows[:30], "me": next((r for r in rows if r["me"]), None), "total": len(rows)}

def merge(data):
    with lock:
        for k, p in data.items():
            if k not in players or players[k]["p"] <= p["p"]: players[k] = p

def upload(method, fields, part):
    body_json = json.dumps(players, ensure_ascii=False).encode()
    b = "----" + secrets.token_hex(12)
    out = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    out += (f'--{b}\r\nContent-Disposition: form-data; name="{part}"; filename="players.json"\r\n'
            'Content-Type: application/json\r\n\r\n').encode() + body_json + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=out,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]

def restore():
    global backup_id
    try: merge(json.load(open(DB, encoding="utf-8")))
    except (OSError, ValueError): pass
    if TOKEN and ADMIN:
        try:
            msg = tg("getChat", chat_id=ADMIN).get("pinned_message") or {}
            doc = msg.get("document") or {}
            if doc.get("file_name") == "players.json":
                path = tg("getFile", file_id=doc["file_id"])["file_path"]
                with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=60) as r:
                    merge(json.load(r))
                backup_id = msg["message_id"]
        except urllib.error.HTTPError as e:
            if e.code != 400: raise
            print("ADMIN_ID noto'g'ri yoki admin botga /start bosmagan", flush=True)
    loaded.set()

def save():
    global backup_id
    if not loaded.is_set() or not dirty.is_set(): return
    dirty.clear()
    try:
        with lock:
            with open(DB, "w", encoding="utf-8") as f: json.dump(players, f, ensure_ascii=False)
        if not (TOKEN and ADMIN): return
        if backup_id:
            try:
                upload("editMessageMedia", {"chat_id": ADMIN, "message_id": backup_id,
                       "media": json.dumps({"type": "document", "media": "attach://f"})}, "f")
                return
            except urllib.error.HTTPError as e:
                if e.code != 400: raise
                backup_id = None
        backup_id = upload("sendDocument", {"chat_id": ADMIN, "disable_notification": "true"}, "document")["message_id"]
        tg("pinChatMessage", chat_id=ADMIN, message_id=backup_id, disable_notification=True)
    except Exception as e:
        dirty.set()
        print("Saqlash xatosi:", str(e).replace(TOKEN or "-", "***"), flush=True)

def saver():
    while True:
        time.sleep(15); save()


class Room:
    def __init__(self, game, mode, level, pid, name, color):
        self.game, self.mode, self.level = game, mode, level
        self.players = {color: (pid, name)}
        if mode == "bot": self.players["b" if color == "w" else "w"] = (None, "Bot")
        self.v, self.rematch, self.uids = 0, set(), {}
        self.seen = {pid: time.time()}
        self.reset()

    def reset(self):
        self.g = GAMES[self.game](); self.result = None; self.last = []
        self.v += 1; self.used = time.time(); self.legal = self.g.moves()
        self.plies, self.scored, self.gain = 0, False, {}

    def finish(self):
        """Faqat onlayn o'yin darajani oshiradi."""
        if self.mode != "online" or not self.result or self.scored: return
        self.scored = True
        if self.plies < MIN_PLIES: return
        winner = self.result[0]
        for c, (pid, _) in self.players.items():
            p = players.get(self.uids.get(pid))
            if not p: continue
            key, pts = ("d", 5) if not winner else (("w", 20) if c == winner else ("l", 0))
            p[key] += 1; p["p"] += pts; self.gain[pid] = pts; dirty.set()
    def end(self, winner, reason):
        self.result = (winner, reason); self.legal = []; self.v += 1; self.finish()

    def color_of(self, pid):
        return next((c for c, p in self.players.items() if p[0] == pid), None)

    def apply(self, m):
        self.last = self.g.info(m)["path"]
        self.g.push(m); self.result = self.g.result()
        self.plies += 1; self.finish()
        self.legal = [] if self.result else self.g.moves()
        self.v += 1; self.used = time.time()

    def maybe_bot(self):
        if self.mode != "bot" or self.result or self.players[self.g.turn][0] is not None: return
        v, g = self.v, self.g.clone()
        def think():
            time.sleep(0.4)
            m = best_move(g, self.level)
            with lock:
                if self.v == v and m: self.apply(m)
        threading.Thread(target=think, daemon=True).start()

    def view(self, code, pid):
        me = self.color_of(pid)
        ready = len(self.players) == 2
        mine = ready and not self.result and me == self.g.turn
        levels = {c: level_of(players[self.uids[p[0]]]["p"]) for c, p in self.players.items()
                  if self.uids.get(p[0]) in players}
        return {"code": code, "v": self.v, "game": self.game, "mode": self.mode,
                "board": self.g.b, "turn": self.g.turn, "you": me, "ready": ready,
                "names": {c: p[1] for c, p in self.players.items()},
                "levels": levels if self.mode == "online" else {}, "gain": self.gain.get(pid),
                "legal": [self.g.info(m) for m in self.legal] if mine else [],
                "last": self.last, "check": self.g.check_square(),
                "result": {"winner": self.result[0], "reason": self.result[1]} if self.result else None,
                "rematch": me in self.rematch,
                "invite": f"https://t.me/{BOT_NAME}" if BOT_NAME else (URL or "")}

def cleanup():
    old = time.time() - 6*3600
    for code in [c for c, r in rooms.items() if r.used < old]: del rooms[code]

def api(path, d):
    pid = str(d.get("pid", ""))[:64]
    if len(pid) < 16: raise ValueError("Noto'g'ri so'rov")
    name = str(d.get("name") or "O'yinchi")[:24]
    if not loaded.wait(20): raise ValueError("Server yuklanmoqda, biroz kuting")
    user = verify(str(d.get("init") or ""))
    uid = None
    if user:
        uid, name = user
        pid = "tg" + uid.rjust(16, "0")
        register(uid, name)
    elif pid.startswith("tg"): raise ValueError("Noto'g'ri so'rov")
    if path == "/api/top": return top(uid)
    with lock:
        now = time.time()
        if path in ("/api/new", "/api/search"):
            cleanup()
            game = d.get("game")
            if game not in GAMES: raise ValueError("Noto'g'ri so'rov")
            online = path == "/api/search"
            if online:
                # uzilib qolgan o'yin bo'lsa, o'shanga qaytaramiz
                for code, r in rooms.items():
                    if r.mode == "online" and not r.result and len(r.players) == 2 and r.color_of(pid):
                        r.seen[pid] = now
                        return r.view(code, pid)
                for code in [c for c, r in rooms.items() if r.mode == "online" and len(r.players) == 1 and r.color_of(pid)]:
                    del rooms[code]
                for code, r in rooms.items():
                    if r.mode != "online" or r.game != game or r.result or len(r.players) != 1: continue
                    other = next(iter(r.players.values()))[0]
                    if now - r.seen.get(other, 0) > FRESH: continue
                    me = "b" if "w" in r.players else "w"
                    r.players[me] = (pid, name); r.seen = {other: now, pid: now}; r.v += 1
                    if uid: r.uids[pid] = uid
                    return r.view(code, pid)
            if len(rooms) >= 500: raise ValueError("Server band, keyinroq urinib ko'ring")
            level = d.get("level", 2)
            if level not in (1, 2, 3): level = 2
            color = secrets.choice("wb") if online else "w"
            code = secrets.token_hex(4)
            r = rooms[code] = Room(game, "online" if online else "bot", level, pid, name, color)
            if uid: r.uids[pid] = uid
            r.maybe_bot()
            return r.view(code, pid)
        code = str(d.get("code", ""))
        r = rooms.get(code)
        if not r: raise ValueError("O'yin topilmadi, menyudan qaytadan boshlang")
        me = r.color_of(pid)
        if not me: raise ValueError("Siz bu o'yinda emassiz")
        r.used = r.seen[pid] = now
        live = r.mode == "online" and len(r.players) == 2 and not r.result
        other = r.players.get("b" if me == "w" else "w", (None,))[0]
        if live and now - r.seen.get(other, now) > GONE: r.end(me, "Raqib chiqib ketdi")
        if path == "/api/state": pass
        elif path == "/api/move":
            i = d.get("i")
            if r.result or len(r.players) < 2 or me != r.g.turn or d.get("v") != r.v \
               or not isinstance(i, int) or not 0 <= i < len(r.legal):
                return r.view(code, pid)
            r.apply(r.legal[i]); r.maybe_bot()
        elif path == "/api/resign":
            if not r.result and len(r.players) == 2:
                r.end("b" if me == "w" else "w", "Taslim bo'lindi")
        elif path == "/api/leave":
            if r.mode == "bot" or len(r.players) < 2: del rooms[code]
            elif not r.result: r.end("b" if me == "w" else "w", "Raqib chiqib ketdi")
            return {"ok": True}
        elif path == "/api/rematch":
            if r.result and r.mode == "bot":
                r.players = {("b" if c == "w" else "w"): p for c, p in r.players.items()}
                r.reset(); r.maybe_bot()
        else: raise ValueError("Noma'lum so'rov")
        return r.view(code, pid)

PAGE = r'''<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Shahmat va Shashka</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
body{background:#17212b;color:#fff;font-family:system-ui,sans-serif;text-align:center;padding:12px;user-select:none}
.wrap{max-width:480px;margin:auto}
h1{font-size:22px;margin:8px 0 14px}
.row{display:flex;gap:8px;margin-bottom:10px}
button,input,select{flex:1;min-width:0;border:0;border-radius:10px;padding:13px;font-size:16px;background:#2b3a4a;color:#fff}
button.on{background:#3390ec}
button.main{background:#31a354;font-weight:600}
.hide{display:none!important}
#board{display:grid;grid-template-columns:repeat(8,1fr);grid-template-rows:repeat(8,1fr);aspect-ratio:1;width:100%;border-radius:6px;overflow:hidden;margin:8px 0;container-type:inline-size}
.sq{display:flex;align-items:center;justify-content:center;position:relative;background:#eed9b6;min-width:0;min-height:0}
.sq.d{background:#a8744f}
.sq.last{box-shadow:inset 0 0 0 100px rgba(255,235,60,.35)}
.sq.sel{box-shadow:inset 0 0 0 100px rgba(40,150,255,.55)}
.sq.chk{background:#e5484d}
.sq.hint::after{content:"";position:absolute;width:30%;height:30%;border-radius:50%;background:rgba(20,110,60,.7)}
.cp{font-size:10cqw;line-height:1}
.cp.w{color:#fff;text-shadow:0 0 2px #000,0 0 2px #000,0 0 1px #000}
.cp.b{color:#111}
.ck{width:76%;height:76%;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:6cqw;box-shadow:0 3px 4px rgba(0,0,0,.5),inset 0 0 0 4px rgba(128,128,128,.35)}
.ck.w{background:#f7f3ea;color:#b8860b}
.ck.b{background:#222;color:#ffd700}
#status{min-height:24px;font-weight:600;margin:6px 0}
.name{opacity:.85;font-size:14px}
#err{color:#ff8a8a;min-height:20px;font-size:14px}
.wrap{position:relative;z-index:1}
#menu{max-width:320px;margin:12vh auto 0;background:rgba(34,48,63,.85);border-radius:16px;padding:14px 14px 6px}
#menu h1{font-size:18px;margin:0 0 12px}
#menu .row{gap:6px;margin-bottom:8px}
#menu button{padding:9px 4px;font-size:14px}
#rain{position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:0}
#rain span{position:absolute;top:-60px;opacity:.28;animation:fall linear infinite}
@keyframes fall{to{transform:translateY(calc(100vh + 120px)) rotate(360deg)}}
.big{font-weight:600}
.blue{background:#3390ec}
.item{display:flex;gap:10px;background:#22303f;border-radius:10px;padding:11px 12px;margin-bottom:6px;text-align:left}
.item.me{background:#2f5d8f}
.item b{width:34px}
.item span{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#my{margin:8px 0;font-size:14px;opacity:.85}
</style>
</head>
<body><div id="rain"></div><div class="wrap">
<div id="menu">
  <h1>♟ Shahmat va Shashka</h1>
  <div class="row" data-k="game"><button data-v="chess" class="on">Shahmat</button><button data-v="checkers">Shashka</button></div>
  <div class="row" data-k="level"><button data-v="1">Oson</button><button data-v="2" class="on">O'rta</button><button data-v="3">Qiyin</button></div>
  <div class="row"><button class="main big" id="start">🤖 Bot bilan</button><button class="blue big" id="online">🌐 Onlayn</button></div>
  <div class="row"><button class="big" id="topbtn">🏆 Daraja top</button></div>
</div>
<div id="rating" class="hide">
  <h1>🏆 Daraja top</h1>
  <div id="list"></div>
  <div id="my"></div>
  <div class="row"><button id="back">Menyu</button></div>
</div>
<div id="play" class="hide">
  <div class="name" id="top"></div>
  <div id="board"></div>
  <div class="name" id="bottom"></div>
  <div id="status"></div>
  <div class="row hide" id="invite"><button id="share" class="main">Do'stni chaqirish</button></div>
  <div class="row hide" id="promo"><button data-p="q">Farzin</button><button data-p="r">Rux</button><button data-p="b">Fil</button><button data-p="n">Ot</button></div>
  <div class="row"><button id="resign">Taslim</button><button id="again" class="hide">Qayta o'ynash</button><button id="home">Menyu</button></div>
</div>
<div id="err"></div>
</div>
<script>
const $=id=>document.getElementById(id), tg=window.Telegram&&Telegram.WebApp;
if(tg){tg.ready();tg.expand();}
let pid;
try{pid=localStorage.getItem('pid')}catch(e){}
if(!pid){pid=Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');try{localStorage.setItem('pid',pid)}catch(e){}}
const name=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user&&tg.initDataUnsafe.user.first_name)||"O'yinchi";
const opt={game:'chess',level:'2'};
let S=null,path=[],pending=null,timer=null,busy=false;
const G={k:'♚',q:'♛',r:'♜',b:'♝',n:'♞',p:'♟'};

document.querySelectorAll('[data-k] button').forEach(b=>b.onclick=()=>{
  const k=b.parentNode.dataset.k; opt[k]=b.dataset.v;
  b.parentNode.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));
});
async function call(path_,data={}){
  const r=await fetch(path_,{method:'POST',body:JSON.stringify({pid,name,init:(tg&&tg.initData)||'',code:S&&S.code,...data})});
  const j=await r.json(); if(!r.ok) throw new Error(j.error); return j;
}
async function act(p,d){
  try{$('err').textContent='';update(await call(p,d));}
  catch(e){$('err').textContent=e.message;}
}
function update(s){
  if(S&&S.code===s.code&&s.v<S.v)return;
  const changed=!S||S.v!==s.v||S.code!==s.code; S=s;
  if(changed){path=[];pending=null;render();}
  show('play');
  if(!timer) poll();
}
function poll(){
  timer=setTimeout(async()=>{
    const code=S&&S.code; if(!code){timer=null;return;}
    try{const s=await call('/api/state'); if(S&&S.code===code){$('err').textContent='';update(s);}}
    catch(e){$('err').textContent=e.message;}
    timer=null; if(S) poll();
  },900);
}
const starts=(m,p)=>p.every((q,i)=>m.path[i]===q);
function targets(){
  if(!path.length)return [];
  const c=S.legal.filter(m=>starts(m,path));
  return [...new Set(c.flatMap(m=>[m.path[path.length],m.path[m.path.length-1]]))];
}
function render(){
  const b=$('board'); b.innerHTML='';
  const flip=S.you==='b', hints=targets(), cur=S.board.slice();
  if(path.length>1){cur[path[path.length-1]]=cur[path[0]];cur[path[0]]='.';}
  for(let i=0;i<64;i++){
    const s=flip?63-i:i, d=document.createElement('div'), r=s>>3, c=s&7;
    d.className='sq'+((r+c)%2?' d':'')+(S.last.includes(s)?' last':'')+(path.includes(s)?' sel':'')+(S.check===s?' chk':'')+(hints.includes(s)?' hint':'');
    const p=cur[s];
    if(p!=='.'){
      const e=document.createElement('span');
      if(S.game==='chess'){e.className='cp '+(p===p.toUpperCase()?'w':'b');e.textContent=G[p.toLowerCase()]+'\uFE0E';}
      else{e.className='ck '+p.toLowerCase();e.textContent=p===p.toUpperCase()?'★':'';}
      d.appendChild(e);
    }
    d.onclick=()=>click(s); b.appendChild(d);
  }
  const col={w:'⚪',b:'⚫'}, me=S.you, op=me==='w'?'b':'w';
  $('top').textContent=col[op]+' '+(S.names[op]||'Qidirilmoqda…')+lv(op);
  $('bottom').textContent=col[me]+' '+S.names[me]+' (siz)'+lv(me);
  let t;
  if(S.result)t=S.result.reason+'. '+(S.result.winner?(S.result.winner===me?'Siz yutdingiz 🏆':'Siz yutqazdingiz'):'');
  else if(!S.ready)t='🔎 Raqib qidirilmoqda…';
  else t=S.turn===me?'Sizning navbatingiz':'Raqib o\'ylayapti…';
  if(S.result&&S.gain!=null)t+=' +'+S.gain+' ball';
  $('status').textContent=t;
  $('invite').classList.toggle('hide',S.ready);
  $('promo').classList.toggle('hide',!pending);
  $('resign').classList.toggle('hide',!!S.result||!S.ready);
  $('again').classList.toggle('hide',!S.result);
  $('again').textContent=S.mode==='bot'?'Qayta o\'ynash':'Yangi raqib';
}
async function send(m){
  if(busy)return; busy=true;
  await act('/api/move',{i:S.legal.indexOf(m),v:S.v}); busy=false;
}
function click(s){
  if(!S.legal.length||busy)return;
  pending=null;
  const next=S.legal.filter(m=>path.length&&starts(m,path)&&m.path[path.length]===s);
  const fin=S.legal.filter(m=>path.length&&starts(m,path)&&m.path[m.path.length-1]===s);
  let done=null;
  if(next.length){
    path.push(s);
    done=next.filter(m=>m.path.length===path.length);
  }else if(fin.length){
    if(fin.every(m=>m.path.join()===fin[0].path.join())) done=fin;
    else $('err').textContent="Bir nechta yo'l bor: kataklarni ketma-ket bosing";
  }else path=S.legal.some(m=>m.path[0]===s)?[s]:[];
  if(done&&done.length){
    if(done[0].promo){pending=done;}else{render();send(done[0]);return;}
  }
  render();
}
$('promo').querySelectorAll('button').forEach(b=>b.onclick=()=>{
  const m=pending&&pending.find(x=>x.promo===b.dataset.p); if(m)send(m);
});
const lv=c=>S.levels[c]?' · '+S.levels[c]+'-daraja':'';
function show(id){
  ['menu','play','rating'].forEach(x=>$(x).classList.toggle('hide',x!==id));
  $('rain').classList.toggle('hide',id!=='menu');
}
let starting=false;
async function begin(mode){
  if(starting)return; starting=true; S=null;
  await act(mode==='bot'?'/api/new':'/api/search',{game:opt.game,level:+opt.level}); starting=false;
}
$('start').onclick=()=>begin('bot');
$('online').onclick=()=>begin('online');
let topTimer=null;
async function loadTop(){
  clearTimeout(topTimer);
  try{
    const d=await call('/api/top'); $('err').textContent='';
    $('list').replaceChildren(...d.top.map(p=>{
      const e=document.createElement('div'); e.className='item'+(p.me?' me':'');
      const add=(tag,t)=>{const x=document.createElement(tag);x.textContent=t;e.appendChild(x);};
      add('b',['🥇','🥈','🥉'][p.rank-1]||p.rank); add('span',p.name); add('em',p.level+'-daraja · '+p.points);
      return e;
    }));
    $('my').textContent=d.me?'Sizning o\'rningiz: '+d.me.rank+' / '+d.total:'Topga kirish uchun o\'yinni Telegram bot orqali oching';
  }catch(e){$('err').textContent=e.message;}
  if(!$('rating').classList.contains('hide')){clearTimeout(topTimer);topTimer=setTimeout(loadTop,5000);}
}
$('topbtn').onclick=()=>{S=null;show('rating');loadTop();};
$('back').onclick=()=>{clearTimeout(topTimer);show('menu');};
for(let i=0;i<24;i++){
  const e=document.createElement('span');
  e.textContent=['♚','♛','♜','♝','♞','♟','⛀','⛂'][i%8]+'\uFE0E';
  e.style.cssText=`left:${Math.random()*95}%;font-size:${20+Math.random()*26}px;animation-duration:${6+Math.random()*8}s;animation-delay:-${Math.random()*14}s`;
  $('rain').appendChild(e);
}
$('resign').onclick=()=>{const go=()=>act('/api/resign');
  if(tg&&tg.isVersionAtLeast&&tg.isVersionAtLeast('6.2'))tg.showConfirm('Taslim bo\'lasizmi?',ok=>ok&&go());else if(confirm('Taslim bo\'lasizmi?'))go();};
$('again').onclick=()=>S.mode==='bot'?act('/api/rematch'):begin('online');
function goHome(){
  if(S)call('/api/leave').catch(()=>{});
  S=null;clearTimeout(timer);timer=null;show('menu');$('err').textContent='';
}
$('home').onclick=()=>{
  if(!(S&&S.mode==='online'&&S.ready&&!S.result))return goHome();
  const q="O'yindan chiqsangiz, yutqazasiz. Chiqasizmi?";
  if(tg&&tg.isVersionAtLeast&&tg.isVersionAtLeast('6.2'))tg.showConfirm(q,ok=>ok&&goHome());else if(confirm(q))goHome();
};
$('share').onclick=()=>{
  const u='https://t.me/share/url?url='+encodeURIComponent(S.invite)+'&text='+encodeURIComponent("Kel, o'ynaymiz!");
  if(tg&&tg.initData)tg.openTelegramLink(u);
  else navigator.clipboard.writeText(S.invite).then(()=>$('err').textContent='Havola nusxalandi');
};
</script>
</body>
</html>
'''

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if urlparse(self.path).path == "/":
            return self.send(200, PAGE.encode(), "text/html; charset=utf-8")
        self.send(404, b"404", "text/plain")
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 16384: raise ValueError("Noto'g'ri so'rov")
            out, code = api(urlparse(self.path).path, json.loads(self.rfile.read(n))), 200
        except (ValueError, TypeError, AttributeError) as e:
            out, code = {"error": str(e)}, 400
        self.send(code, json.dumps(out).encode(), "application/json")

def tg(method, **params):
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(params).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]

def bot():
    global BOT_NAME
    offset = 0
    while True:
        try:
            if not loaded.is_set(): restore()
            if not BOT_NAME:
                BOT_NAME = tg("getMe")["username"]
                if URL.startswith("https://"):
                    tg("setChatMenuButton", menu_button={"type": "web_app", "text": "O'yin", "web_app": {"url": URL}})
                print(f"Bot ishga tushdi: @{BOT_NAME}", flush=True)
            for u in tg("getUpdates", offset=offset, timeout=50):
                offset = u["update_id"] + 1
                msg = u.get("message") or {}
                if msg.get("chat", {}).get("type") != "private": continue
                parts = msg.get("text", "").split()
                sender = msg.get("from") or {}
                if parts[:1] == ["/id"]:
                    tg("sendMessage", chat_id=msg["chat"]["id"], text=f"Sizning ID: {sender.get('id')}"); continue
                if parts[:1] == ["/start"] and "id" in sender:
                    register(str(sender["id"]), str(sender.get("first_name") or "O'yinchi")[:24])
                room = parts[1] if len(parts) > 1 and parts[0] == "/start" and parts[1].isalnum() else ""
                if not URL.startswith("https://"):
                    tg("sendMessage", chat_id=msg["chat"]["id"], text="O'yin manzili (WEBAPP_URL) hali sozlanmagan."); continue
                link = URL + (f"/?room={room}" if room else "/")
                tg("sendMessage", chat_id=msg["chat"]["id"],
                   text="Sizni o'yinga taklif qilishdi!" if room else "♟ Shahmat va shashka. Do'st bilan yoki botga qarshi o'ynang.",
                   reply_markup={"inline_keyboard": [[{"text": "Qo'shilish" if room else "O'ynash", "web_app": {"url": link}}]]})
        except Exception as e:
            print("Bot xatosi:", str(e).replace(TOKEN, "***"), flush=True)
            time.sleep(5)

if __name__ == "__main__":
    def stop(*_): save(); sys.exit(0)
    signal.signal(signal.SIGTERM, stop)
    threading.Thread(target=saver, daemon=True).start()
    if TOKEN: threading.Thread(target=bot, daemon=True).start()
    else:
        print("BOT_TOKEN yo'q: faqat web-server ishlaydi", flush=True); restore()
    print(f"Server: http://localhost:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
