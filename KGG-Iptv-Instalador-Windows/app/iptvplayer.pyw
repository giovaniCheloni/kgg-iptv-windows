# -*- coding: utf-8 -*-
# KGG Iptv (versão Python) - roda sem .exe próprio, então não é bloqueado pelo Controle Inteligente de Aplicativos.
import json, os, re, sys, time, shutil, socket, tempfile, threading, subprocess, webbrowser, hashlib, hmac, secrets, unicodedata
import http.server, socketserver
import urllib.request, urllib.parse, urllib.error

APP_VERSION = "2.24-py"
HERE = os.path.dirname(os.path.abspath(__file__))
FIXED = ("127.0.0.1", 17845)
IS_WIN = os.name == "nt"
USER_AGENTS = [
    "VLC/3.0.20 LibVLC/3.0.20",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "IPTVSmartersPro",
    "okhttp/4.12.0",
]
store_lock = threading.Lock()

# ---------- util ----------
def any_str(v):
    if v is None: return ""
    if isinstance(v, bool): return str(v).lower()
    if isinstance(v, float): return str(int(v)) if v.is_integer() else str(v)
    return str(v)

UAS = ["Mozilla/5.0 IPTVPlayer", "VLC/3.0.20 LibVLC/3.0.20", "okhttp/4.12.0", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"]

def http_get(u, timeout=60):
    if not u.startswith("http"):
        with open(u.strip('"'), "rb") as f: return f.read().decode("utf-8", "replace")
    last = None
    for ua in UAS:
        req = urllib.request.Request(u, headers={"User-Agent": ua, "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = Exception("HTTP %d" % e.code)
            if e.code not in (401, 403, 406, 429, 458, 884): raise last     # só tenta outro User-Agent quando o servidor parece bloquear o programa
        except urllib.error.URLError as e:
            raise Exception("sem conexão com o servidor (%s)" % (getattr(e, "reason", e)))
    raise last

def split_getphp(u):
    """link M3U do tipo http://host/get.php?username=U&password=P&type=m3u_plus -> (host, user, senha); senão None"""
    try:
        pu = urllib.parse.urlparse(u.strip())
        if pu.scheme not in ("http", "https") or not pu.path.lower().endswith("get.php"): return None
        q = urllib.parse.parse_qs(pu.query)
        us, pw = (q.get("username") or [""])[0], (q.get("password") or [""])[0]
        if not us or not pw: return None
        return ("%s://%s" % (pu.scheme, pu.netloc), us, pw)
    except Exception: return None

def xtream_any(host, user, pw):
    """tenta o endereço como foi digitado e, se falhar por conexão/SSL, o mesmo endereço com http:// (ou https://). Devolve (itens, host que funcionou)"""
    host = host.strip().rstrip("/")
    if not re.match(r"(?i)^https?://", host): host = "http://" + host
    alts = [host]
    alts.append(("http://" + host[8:]) if host.lower().startswith("https://") else ("https://" + host[7:]))
    err = None
    for h in alts:
        try: return xtream(h, user, pw), h
        except Exception as e:
            err = e
    raise err

def store_path():
    d = os.environ.get("IPTV_DATA_DIR")
    if not d:
        base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
        d = os.path.join(base, "KGGIptv")
        old = os.path.join(base, "IPTVPlayer")      # pasta da versão anterior: copia uma vez para não perder playlists/favoritos/senha
        if not os.path.isdir(d) and os.path.isdir(old):
            try: __import__("shutil").copytree(old, d)
            except Exception: pass
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "data.json")

def vlc_log_path(): return os.path.join(tempfile.gettempdir(), "iptvplayer-vlc.log")

# ---------- listas ----------
ATTR = re.compile(r'([\w-]+)="([^"]*)"')
VIDEO_EXT = re.compile(r'\.(mp4|mkv|avi)(\?|$)')

def parse_m3u(text):
    out, name, group, logo = [], None, "Sem categoria", ""
    for raw in text.splitlines():
        l = raw.strip()
        if l.startswith("#EXTINF"):
            group, logo = "Sem categoria", ""
            for k, v in ATTR.findall(l):
                if k == "tvg-logo": logo = v
                elif k == "group-title" and v: group = v
            name = l.rsplit(",", 1)[-1].strip() if "," in l else ""
        elif l and not l.startswith("#") and name is not None:
            kind = "movie" if ("/movie/" in l or "/series/" in l or VIDEO_EXT.search(l)) else "live"
            out.append({"name": name, "group": group, "logo": logo, "url": l, "kind": kind})
            name = None
    return out

def xtream(host, user, pw):
    host = host.rstrip("/")
    api = "%s/player_api.php?username=%s&password=%s" % (host, urllib.parse.quote(user), urllib.parse.quote(pw))
    out = []
    for kind, act, cat in (("live", "get_live_streams", "get_live_categories"),
                           ("movie", "get_vod_streams", "get_vod_categories"),
                           ("series", "get_series", "get_series_categories")):
        try:
            cats = {any_str(c.get("category_id")): any_str(c.get("category_name"))
                    for c in json.loads(http_get(api + "&action=" + cat)) if isinstance(c, dict)}
        except Exception:
            if kind == "live": raise
            continue
        try:
            sl = json.loads(http_get(api + "&action=" + act))
        except Exception:
            if kind == "live": raise Exception("resposta inválida (credenciais incorretas?)")
            continue
        if not isinstance(sl, list):
            if kind == "live": raise Exception("resposta inválida (credenciais incorretas?)")
            continue
        for s in sl:
            g = cats.get(any_str(s.get("category_id"))) or "Sem categoria"
            it = {"name": any_str(s.get("name")), "group": g, "kind": kind, "rating": any_str(s.get("rating"))}
            try: it["added"] = int(any_str(s.get("added")) or 0)
            except ValueError: it["added"] = 0
            if kind == "live":
                it["id"] = any_str(s.get("stream_id")); it["logo"] = any_str(s.get("stream_icon"))
                it["url"] = "%s/live/%s/%s/%s.m3u8" % (host, user, pw, it["id"])
            elif kind == "movie":
                it["id"] = any_str(s.get("stream_id")); it["logo"] = any_str(s.get("stream_icon"))
                ext = any_str(s.get("container_extension")) or "mp4"
                it["url"] = "%s/movie/%s/%s/%s.%s" % (host, user, pw, it["id"], ext)
            else:
                it["id"] = any_str(s.get("series_id")); it["logo"] = any_str(s.get("cover"))
                try: it["added"] = int(any_str(s.get("last_modified")) or 0)
                except ValueError: pass
            out.append(it)
    return out

def series_info(host, user, pw, sid):
    host = host.rstrip("/")
    b = http_get("%s/player_api.php?username=%s&password=%s&action=get_series_info&series_id=%s" % (
        host, urllib.parse.quote(user), urllib.parse.quote(pw), urllib.parse.quote(sid)))
    try:
        jd = json.loads(b); eps = jd.get("episodes")
    except Exception as e: raise Exception("resposta inválida do servidor (%s)" % e)
    info = meta_of(jd.get("info") if isinstance(jd, dict) else None)
    by = {}
    if isinstance(eps, dict):
        by = {k: v for k, v in eps.items() if isinstance(v, list)}
    elif isinstance(eps, list):
        if eps and all(isinstance(x, list) for x in eps):
            for i, lst in enumerate(eps):
                s = str(i + 1)
                if lst and isinstance(lst[0], dict) and any_str(lst[0].get("season")): s = any_str(lst[0].get("season"))
                by.setdefault(s, []).extend(lst)
        else:
            for e in eps:
                if isinstance(e, dict): by.setdefault(any_str(e.get("season")) or "1", []).append(e)
    out = {}
    for season, lst in by.items():
        for i, e in enumerate(lst):
            if not isinstance(e, dict): continue
            eid = any_str(e.get("id"))
            if not eid: continue
            ext = any_str(e.get("container_extension")) or "mp4"
            num = any_str(e.get("episode_num")) or str(i + 1)
            out.setdefault(season, []).append({"title": any_str(e.get("title")) or "Episódio " + num, "num": num,
                "url": "%s/series/%s/%s/%s.%s" % (host, user, pw, eid, ext)})
    if not out: raise Exception("o servidor não retornou episódios para esta série (pode estar vazia ou ter sido removida)")
    return out, info

def meta_of(i):
    """extrai sinopse/trailer/fundo de um bloco 'info' do Xtream (formatos variam entre provedores)"""
    if not isinstance(i, dict): i = {}
    bd = i.get("backdrop_path"); bd = bd[0] if isinstance(bd, list) and bd else bd
    return {"plot": any_str(i.get("plot")) or any_str(i.get("description")),
            "trailer": any_str(i.get("youtube_trailer")) or any_str(i.get("trailer")),
            "backdrop": any_str(bd), "cover": any_str(i.get("cover")) or any_str(i.get("movie_image")) or any_str(i.get("cover_big")),
            "genre": any_str(i.get("genre")), "year": (any_str(i.get("releasedate")) or any_str(i.get("releaseDate")) or any_str(i.get("release_date")))[:4],
            "cast": any_str(i.get("cast")) or any_str(i.get("actors")), "director": any_str(i.get("director")),
            "duration": any_str(i.get("duration")), "rating": any_str(i.get("rating"))}

def vod_info(host, user, pw, vid):
    host = host.rstrip("/")
    b = http_get("%s/player_api.php?username=%s&password=%s&action=get_vod_info&vod_id=%s" % (
        host, urllib.parse.quote(user), urllib.parse.quote(pw), urllib.parse.quote(vid)))
    try: jd = json.loads(b)
    except Exception: return meta_of(None)
    return meta_of(jd.get("info") if isinstance(jd, dict) else None)

def account(host, user, pw):
    j = json.loads(http_get("%s/player_api.php?username=%s&password=%s" % (host.rstrip("/"), urllib.parse.quote(user), urllib.parse.quote(pw))))
    ui = j.get("user_info")
    if not isinstance(ui, dict): raise Exception("resposta inválida do servidor")
    exp = ""
    e = ui.get("exp_date")
    if e in (None, ""): exp = "sem vencimento"
    else:
        try: exp = time.strftime("%d/%m/%Y", time.localtime(int(e)))
        except Exception: exp = any_str(e)
    si = j.get("server_info") or {}
    srv = ""
    if si.get("url"):
        proto = any_str(si.get("server_protocol")) or "http"
        port = any_str(si.get("https_port")) if proto == "https" and si.get("https_port") else any_str(si.get("port"))
        srv = "%s://%s%s" % (proto, any_str(si.get("url")), (":" + port) if port else "")
    return {"server": srv, "status": any_str(ui.get("status")), "exp": exp,
            "active": any_str(ui.get("active_cons")), "max": any_str(ui.get("max_connections")), "auth": any_str(ui.get("auth"))}

# ---------- teste do link ----------
class NoRedirectFollow(urllib.request.HTTPRedirectHandler): pass

def probe(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Range": "bytes=0-1"})
    try:
        r = urllib.request.urlopen(req, timeout=10)
        status, ctype, final = r.status, r.headers.get("Content-Type", ""), r.geturl()
        body = ""
        if ctype.lower().startswith(("text/", "application/json")): body = r.read(200).decode("utf-8", "replace")
        r.close()
        return {"status": status, "ctype": ctype, "body": body, "final": final, "err": None}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "ctype": e.headers.get("Content-Type", "") if e.headers else "", "body": "", "final": url, "err": None}
    except Exception as e:
        return {"status": 0, "ctype": "", "body": "", "final": url, "err": str(getattr(e, "reason", e))}

def probe_ok(p):
    if p["status"] not in (200, 206): return False
    return not p["ctype"].lower().startswith(("text/html", "application/json"))

def explain(p):
    s = p["status"]
    if p["err"]:
        return ("Não foi possível conectar ao servidor do vídeo (%s). Causas comuns: o provedor de internet bloqueia o endereço "
                "(teste trocar o DNS do Windows para 1.1.1.1 / 8.8.8.8 ou usar uma VPN), o servidor de streaming está fora do ar, "
                "ou o link usa uma porta bloqueada na sua rede." % p["err"])
    if s in (200, 206):
        m = "O servidor respondeu com uma página de texto em vez do vídeo"
        if p["body"].strip(): m += ': "%s"' % p["body"].strip()
        return m + ". Normalmente significa conta vencida ou bloqueada."
    if s in (401, 403): return "O servidor recusou o acesso (HTTP %d): assinatura vencida, usuário/senha incorretos, limite de conexões ou bloqueio do seu IP." % s
    if s == 404: return "O servidor não tem esse arquivo (HTTP 404): o título foi removido ou o link na lista está quebrado. Teste outro título."
    if s in (429, 509, 458): return "Limite de conexões ou de requisições atingido (HTTP %d): feche outros players/dispositivos usando a conta e tente de novo." % s
    if s >= 500: return "Erro no servidor do provedor (HTTP %d). Tente novamente mais tarde." % s
    return "O servidor respondeu HTTP %d." % s

# ---------- player ----------
def find_player(custom=""):
    custom = (custom or "").strip().strip('"').strip()
    if custom and os.path.isfile(custom): return custom
    if not IS_WIN:
        return shutil.which("vlc") or shutil.which("mpv") or ""
    cands = []
    for env in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        d = os.environ.get(env)
        if d: cands += [os.path.join(d, "VideoLAN", "VLC", "vlc.exe"), os.path.join(d, "mpv", "mpv.exe")]
    la = os.environ.get("LOCALAPPDATA")
    if la: cands += [os.path.join(la, "Programs", "VideoLAN", "VLC", "vlc.exe"), os.path.join(la, "Programs", "mpv", "mpv.exe")]
    for p in cands:
        if os.path.isfile(p): return p
    try:
        import winreg
        for hive, sub in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\VideoLAN\VLC"), (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\VideoLAN\VLC"), (winreg.HKEY_CURRENT_USER, r"SOFTWARE\VideoLAN\VLC")):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    p = os.path.join(winreg.QueryValueEx(k, "InstallDir")[0], "vlc.exe")
                    if os.path.isfile(p): return p
            except OSError: pass
    except ImportError: pass
    return shutil.which("vlc") or shutil.which("mpv") or ""

KNOWN = [  # (nome, [subpastas relativas a Program Files], executáveis)
    ("VLC media player", [r"VideoLAN\VLC"], ["vlc.exe"]),
    ("mpv", ["mpv", r"mpv-player"], ["mpv.exe"]),
    ("MPC-HC", ["MPC-HC", r"MPC-HC64", r"K-Lite Codec Pack\MPC-HC64", r"K-Lite Codec Pack\MPC-HC"], ["mpc-hc64.exe", "mpc-hc.exe"]),
    ("MPC-BE", ["MPC-BE", r"MPC-BE x64"], ["mpc-be64.exe", "mpc-be.exe"]),
    ("PotPlayer", [r"DAUM\PotPlayer", "PotPlayer"], ["PotPlayerMini64.exe", "PotPlayerMini.exe"]),
    ("SMPlayer", ["SMPlayer"], ["smplayer.exe"]),
    ("KMPlayer", ["The KMPlayer", "KMPlayer 64X"], ["KMPlayer64.exe", "KMPlayer.exe"]),
    ("Kodi", ["Kodi"], ["kodi.exe"]),
]

def detect_players(custom=None):
    found, seen = [], set()
    def add(name, path, builtin=True):
        key = os.path.normcase(os.path.abspath(path))
        if key in seen or not os.path.isfile(path): return
        seen.add(key); found.append({"name": name, "path": path, "builtin": builtin})
    if IS_WIN:
        roots = [os.environ.get(e) for e in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")]
        la = os.environ.get("LOCALAPPDATA")
        if la: roots.append(os.path.join(la, "Programs"))
        for name, dirs, exes in KNOWN:
            for r in filter(None, roots):
                for d in dirs:
                    for e in exes: add(name, os.path.join(r, d, e))
        p = find_player("")
        if p: add("VLC media player" if "vlc" in p.lower() else "mpv", p)
    for name, exes in (("VLC media player", ["vlc"]), ("mpv", ["mpv"]), ("SMPlayer", ["smplayer"]), ("MPC-HC", ["mpc-hc64", "mpc-hc"]), ("PotPlayer", ["PotPlayerMini64"])):
        for e in exes:
            w = shutil.which(e)
            if w: add(name, w)
    for c in (custom or []):
        if isinstance(c, dict) and c.get("path"):
            add(c.get("name") or os.path.splitext(os.path.basename(c["path"]))[0], c["path"].strip().strip('"'), False)
    return found

def build_cmd(path, url, ua=""):
    b = os.path.basename(path).lower()
    if "vlc" in b:
        a = [path] + (["--http-user-agent=" + ua] if ua else []) + ["--file-logging", "--logfile=" + vlc_log_path(), "--log-verbose=2", url]
    elif "mpv" in b:
        a = [path] + (["--user-agent=" + ua] if ua else []) + ["--log-file=" + vlc_log_path(), url]
    else:
        a = [path, url]
    return a, ("vlc" in b or "mpv" in b)

def spawn(args):
    kw = {}
    if IS_WIN: kw["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(args, **kw)

def api_play(q):
    url = q.get("url", "")
    if not url.startswith("http"): return {"error": "URL inválida"}
    chosen = (q.get("player") or "").strip().strip('"')
    if chosen:
        if not os.path.isfile(chosen): return {"error": "O player escolhido não foi encontrado: " + chosen + ". Escolha outro em Ajustes > Player de vídeo."}
        p = chosen
    else:
        p = find_player("")
    if not p: return {"error": "Nenhum player de vídeo encontrado.", "needPlayer": True}
    ua, note = "", ""
    if not q.get("force"):
        last = None
        for i, cand in enumerate(USER_AGENTS):
            last = probe(url, cand)
            if last["err"]: break
            if probe_ok(last):
                if i > 0: ua, note = cand, " (usando outro User-Agent, o servidor bloqueava o padrão do VLC)"
                break
            if last["status"] not in (400, 401, 403, 404, 406, 458): break
        if last is not None and (last["err"] or not probe_ok(last)):
            msg = explain(last)
            if not last["err"] and last["final"] and last["final"] != url: msg += " (redirecionado para %s)" % last["final"]
            return {"error": msg, "status": last["status"], "canForce": True}
    try: os.remove(vlc_log_path())
    except OSError: pass
    args, supports_ua = build_cmd(p, url, ua)
    if ua and not supports_ua: note = " (o servidor bloqueia o User-Agent padrão; se não abrir, use VLC ou mpv)"
    try: spawn(args)
    except Exception as e: return {"error": "Não foi possível abrir %s: %s" % (p, e)}
    return {"msg": "Aberto em " + os.path.splitext(os.path.basename(p))[0] + note}

def api_browse():
    if os.environ.get("IPTV_NO_TK"): return {"error": "seletor de arquivos indisponível"}
    out = os.path.join(tempfile.gettempdir(), "iptvplayer-browse.txt")
    try: os.remove(out)
    except OSError: pass
    code = ("import sys\nfrom tkinter import Tk, filedialog\nr=Tk(); r.withdraw(); r.attributes('-topmost',True)\n"
            "p=filedialog.askopenfilename(title='Escolha o programa de vídeo', filetypes=[('Programas','*.exe'),('Todos os arquivos','*.*')])\n"
            "open(sys.argv[1],'w',encoding='utf-8').write(p or '')")
    exe = sys.executable
    try:
        subprocess.run([exe, "-c", code, out], timeout=300, creationflags=(0x08000000 if IS_WIN else 0), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out, "r", encoding="utf-8") as f: path = f.read().strip()
    except Exception as e:
        return {"error": "seletor de arquivos indisponível (%s)" % e}
    return {"path": path}

# ---------------- Jogos do Dia (ESPN, API pública sem chave) ----------------
GAMES_BASE = os.environ.get("IPTV_GAMES_BASE", "https://site.api.espn.com/apis/site/v2/sports")
SOCCER = [("bra.1", "Brasileirão Série A"), ("bra.2", "Brasileirão Série B"), ("bra.copa_do_brazil", "Copa do Brasil"),
          ("conmebol.libertadores", "Libertadores"), ("conmebol.sudamericana", "Sul-Americana"),
          ("uefa.champions", "Champions League"), ("uefa.europa", "Europa League"), ("eng.1", "Premier League"),
          ("esp.1", "LaLiga"), ("ita.1", "Serie A"), ("ger.1", "Bundesliga"), ("fra.1", "Ligue 1"),
          ("por.1", "Primeira Liga"), ("usa.1", "MLS"), ("arg.1", "Liga Argentina"), ("fifa.world", "Copa do Mundo")]
SPORTS = [("soccer", "Futebol", "soccer", SOCCER), ("nba", "NBA", "basketball", [("nba", "NBA")]), ("nfl", "NFL", "football", [("nfl", "NFL")]), ("ufc", "UFC", "mma", [("ufc", "UFC")])]
GAMES_CACHE = {}

def _team(c):
    t = (c or {}).get("team") or {}
    logo = t.get("logo") or ""
    if not logo and t.get("logos"): logo = (t["logos"][0] or {}).get("href", "")
    return {"name": any_str(t.get("displayName")), "short": any_str(t.get("shortDisplayName")) or any_str(t.get("abbreviation")),
            "abbr": any_str(t.get("abbreviation")), "logo": logo, "score": any_str((c or {}).get("score"))}

def _bnames(*objs):
    """emissoras informadas ao vivo pela ESPN (broadcasts + geoBroadcasts), sem repetição"""
    out = []
    for o in objs:
        if not isinstance(o, dict): continue
        for b in (o.get("broadcasts") or []):
            for n in (b.get("names") or []): out.append(any_str(n))
        for b in (o.get("geoBroadcasts") or []):
            n = any_str(((b or {}).get("media") or {}).get("shortName"))
            if n: out.append(n)
    seen, res = set(), []
    for n in out:
        if n and n.lower() not in seen: seen.add(n.lower()); res.append(n)
    return res[:4]

def _fighter(c):
    a = (c or {}).get("athlete") or {}
    fid = any_str(a.get("id")) or any_str((c or {}).get("id"))
    hs = (a.get("headshot") or {}).get("href") if isinstance(a.get("headshot"), dict) else any_str(a.get("headshot"))
    if not hs and fid: hs = "https://a.espncdn.com/i/headshots/mma/players/full/%s.png" % fid
    nm = any_str(a.get("displayName")) or any_str(a.get("fullName"))
    rec = ""
    for r in ((c or {}).get("records") or []):
        rec = any_str((r or {}).get("summary")) or rec
    return {"name": nm, "short": any_str(a.get("shortName")) or nm, "abbr": "".join(w[0] for w in nm.split()[:2]).upper(),
            "logo": hs or "", "flag": any_str((a.get("flag") or {}).get("href")), "score": "", "record": rec, "winner": bool((c or {}).get("winner"))}

def _ufc_event(key, lname, ev):
    comps = ev.get("competitions") or []
    if not comps: return None
    main = comps[-1]; cs = sorted(main.get("competitors") or [], key=lambda c: c.get("order", 9))
    if len(cs) < 2: return None
    st = ev.get("status") or {}; ty = st.get("type") or {}
    v = (ev.get("venues") or [{}])[0] if ev.get("venues") else (main.get("venue") or {})
    ad = v.get("address") or {}
    card = []
    for cp in comps[::-1][:14]:
        c2 = sorted(cp.get("competitors") or [], key=lambda c: c.get("order", 9))
        if len(c2) >= 2: card.append({"a": _fighter(c2[0])["short"], "b": _fighter(c2[1])["short"], "cls": any_str((cp.get("type") or {}).get("abbreviation"))})
    return {"id": any_str(ev.get("id")), "sport": key, "league": any_str(ev.get("shortName")) or lname, "title": any_str(ev.get("name")),
            "start": any_str(ev.get("date")), "main_start": any_str(main.get("date")) or any_str(ev.get("date")),
            "state": any_str(ty.get("state")) or "pre", "status": any_str(ty.get("shortDetail")) or any_str(ty.get("description")),
            "t1": _fighter(cs[0]), "t2": _fighter(cs[1]), "cls": any_str((main.get("type") or {}).get("abbreviation")), "card": card,
            "venue": ", ".join(x for x in (any_str(v.get("fullName")), any_str(ad.get("city")), any_str(ad.get("country"))) if x),
            "tv": _bnames(ev, main)}

def _event(key, lname, ev):
    if key == "ufc": return _ufc_event(key, lname, ev)
    comp = (ev.get("competitions") or [{}])[0]; cs = comp.get("competitors") or []
    if len(cs) < 2: return None
    home = next((c for c in cs if c.get("homeAway") == "home"), cs[0]); away = next((c for c in cs if c.get("homeAway") == "away"), cs[1])
    st = ev.get("status") or {}; ty = st.get("type") or {}
    pair = (away, home) if key != "soccer" else (home, away)   # esportes dos EUA: visitante @ mandante
    return {"id": any_str(ev.get("id")), "sport": key, "league": lname, "start": any_str(ev.get("date")),
            "state": any_str(ty.get("state")) or "pre", "status": any_str(ty.get("shortDetail")) or any_str(ty.get("description")),
            "t1": _team(pair[0]), "t2": _team(pair[1]), "venue": any_str((comp.get("venue") or {}).get("fullName")),
            "tv": _bnames(ev, comp)}

def _parse_start(sv):
    for f in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ"):
        try: return __import__('datetime').datetime.strptime(sv, f)
        except Exception: pass
    return None

def api_games(date, tz_min, force=False):
    """jogos do dia local `date` (YYYYMMDD); tz_min = Date.getTimezoneOffset() do navegador"""
    import datetime as _dt, concurrent.futures as _cf
    if not re.fullmatch(r"\d{8}", date or ""): raise Exception("data inválida")
    tz_min = int(tz_min or 0)
    d0 = _dt.datetime.strptime(date, "%Y%m%d")
    lo = d0 + _dt.timedelta(minutes=tz_min); hi = lo + _dt.timedelta(days=1)       # intervalo do dia local, em UTC
    ck = (date, tz_min); hit = GAMES_CACHE.get(ck)
    if hit and not force and time.time() - hit[0] < 60: return hit[1]
    days = sorted({lo.strftime("%Y%m%d"), (hi - _dt.timedelta(seconds=1)).strftime("%Y%m%d")})
    jobs = [(k, ln, sp, slug, lname, dd) for (k, ln, sp, leagues) in SPORTS for (slug, lname) in leagues for dd in days]
    def one(j):
        k, ln, sp, slug, lname, dd = j
        u = "%s/%s/%s/scoreboard?dates=%s&limit=100" % (GAMES_BASE, sp, slug, dd)
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r: data = json.loads(r.read().decode("utf-8", "replace"))
        return [e for e in (_event(k, lname, ev) for ev in (data.get("events") or [])) if e]
    out, seen, fail = [], set(), 0
    with _cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for f in futs:
            try:
                for e in f.result(timeout=60):
                    st = _parse_start(e["start"])
                    if not st or not (lo <= st < hi) or (e["sport"], e["id"]) in seen: continue
                    seen.add((e["sport"], e["id"])); out.append(e)
            except urllib.error.HTTPError: pass          # liga sem rodada nessa data / inexistente: normal
            except Exception: fail += 1
    if not out and fail >= len(jobs) // 2: raise Exception("não consegui acessar o serviço de jogos (verifique a internet)")
    out.sort(key=lambda e: e["start"])
    try:
        attach_guide(out, force); out.extend(guide_only(out, lo, hi, date)); out.sort(key=lambda e: e["start"])
        fill_logos(out)
    except Exception: pass
    res = {"games": out, "date": date}
    GAMES_CACHE[ck] = (time.time(), res)
    return res


# ---------- guia de TV do futebol (site Mantos do Futebol) ----------
GUIDE_URL = os.environ.get("IPTV_GUIDE_URL") or "https://mantosdofutebol.com.br/guia-de-jogos-tv-hoje-ao-vivo/"
GUIDE = {"t": 0.0, "rows": []}
_STOP = {"fc", "ec", "sc", "cf", "ac", "fk", "de", "da", "do", "the", "club", "clube", "futebol", "clubede", "cd", "ca", "sd", "afc", "rc", "as", "us"}

def _fold(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)

def _toks(s): return {t for t in _fold(s).split() if t not in _STOP and (len(t) >= 3)}

def parse_guide(html_text):
    """lê o texto da página: títulos de data 'Domingo – 06/12', jogos '16h00 – A x B – Competição' e a linha 'Canais: ...'"""
    import html as _h
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html_text)
    t = re.sub(r"(?i)</?(h[1-6]|p|li|ul|ol|br|div|tr|section|article)\b[^>]*>", "\n", t)
    t = _h.unescape(re.sub(r"(?s)<[^>]+>", "", t)).replace("\xa0", " ")
    rows, day, cur = [], None, None
    for ln in (x.strip() for x in t.split("\n")):
        if not ln: continue
        m = re.match(r"(?i)^(?:segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)\b[^\d]{0,20}(\d{1,2})/(\d{1,2})\s*$", ln)
        if m: day = (int(m.group(1)), int(m.group(2))); cur = None; continue
        chan = None
        if re.search(r"(?i)\bcanais?\s*:", ln):
            sp = re.split(r"(?i)\bcanais?\s*:", ln, maxsplit=1); ln, chan = sp[0].strip(), sp[1]
        g = re.match(r"^(\d{1,2})\s*[hH:]\s*(\d{2})?\s*[–—-]\s*(.+?)\s+[xX×]\s+(.+?)(?:\s+[–—]\s+|\s+-\s+)(.+)$", ln) if ln else None
        if g and day:
            cur = {"day": day, "hm": int(g.group(1)) * 60 + int(g.group(2) or 0), "a": g.group(3).strip(), "b": g.group(4).strip(), "comp": g.group(5).strip(), "ch": []}
            rows.append(cur)
        if chan and cur is not None and not cur["ch"]:
            parts = re.split(r"\s*(?:,|;|\s+e\s+|\s+\+\s+)\s*", chan.strip().rstrip("."))
            cur["ch"] = [x.strip(" .*") for x in parts if x.strip(" .*")][:8]
    return [r for r in rows if r["ch"]]

def guide_rows(force=False):
    if not force and GUIDE["rows"] and time.time() - GUIDE["t"] < 600: return GUIDE["rows"]
    if time.time() - GUIDE["t"] < 30 and GUIDE["t"]: return GUIDE["rows"]       # no máximo 1 consulta ao site a cada 30 s
    GUIDE["t"] = time.time()
    try:
        req = urllib.request.Request(GUIDE_URL, headers={"User-Agent": "Mozilla/5.0 (KGG Iptv)", "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=10) as r: raw = r.read(3000000).decode("utf-8", "replace")
        rows = parse_guide(raw)
        if rows: GUIDE["rows"] = rows
    except Exception: pass
    return GUIDE["rows"]

def _same_team(guide_name, t):
    g = _toks(guide_name)
    for cand in (t.get("name"), t.get("short"), t.get("abbr")):
        c = _toks(cand)
        if g and c and (g & c): return True
    return False

def attach_guide(games, force=False):
    """acrescenta g["guide"] = [canais] aos jogos de futebol que aparecem no guia (horário de Brasília)"""
    import datetime as _dt
    rows = guide_rows(force)
    if not rows: return
    for g in games:
        if g.get("sport") != "soccer": continue
        st = _parse_start(g.get("start", ""))
        if not st: continue
        br = st - _dt.timedelta(hours=3); hm = br.hour * 60 + br.minute
        for r in rows:
            if r["day"] != (br.day, br.month) or abs(r["hm"] - hm) > 45: continue
            if (_same_team(r["a"], g["t1"]) and _same_team(r["b"], g["t2"])) or (_same_team(r["a"], g["t2"]) and _same_team(r["b"], g["t1"])):
                g["guide"] = r["ch"]; break


def guide_only(out, lo, hi, date):
    """jogos que estão no guia de TV mas a ESPN não trouxe (ex.: liga com outro código): entram no app só com times, horário e canais"""
    import datetime as _dt, hashlib
    rows = GUIDE["rows"]
    if not rows: return []
    have = set()
    for g in out:
        if g.get("sport") == "soccer": have.add(g.get("id"))
    res, y0 = [], _dt.datetime.strptime(date, "%Y%m%d").year
    now = _dt.datetime.utcnow()
    for r in rows:
        d, m = r["day"]
        for yy in (y0 - 1, y0, y0 + 1):
            try: st = _dt.datetime(yy, m, d) + _dt.timedelta(minutes=r["hm"] + 180)      # horário de Brasília -> UTC
            except ValueError: continue
            if lo <= st < hi: break
        else: continue
        if any(g.get("guide") is r["ch"] for g in out): continue
        if any(g.get("sport") == "soccer" and g.get("guide") == r["ch"] and abs((_parse_start(g["start"]) - st).total_seconds()) < 2700 for g in out if _parse_start(g.get("start", ""))): continue
        def tm(n): return {"name": n, "short": n, "abbr": (re.sub(r"[^A-Za-z]", "", _fold(n).upper())[:3] or "?"), "logo": "", "score": ""}
        state = "pre" if now < st else ("in" if now < st + _dt.timedelta(hours=2) else "post")
        res.append({"id": "g" + hashlib.md5((r["a"] + r["b"] + st.isoformat()).encode()).hexdigest()[:10], "sport": "soccer",
                    "league": re.sub(r"\s*\(.*?\)\s*$", "", r["comp"]) or "Futebol", "start": st.strftime("%Y-%m-%dT%H:%MZ"), "state": state,
                    "status": "Horário previsto pelo guia" if state != "pre" else "", "t1": tm(r["a"]), "t2": tm(r["b"]), "venue": "", "tv": [], "guide": r["ch"], "src": "guia"})
    return res[:40]


# ---------- escudos: índice nome->logo das ligas (ESPN /teams), usado quando o jogo vem só do guia de TV ----------
TEAMIDX = {"t": 0.0, "rows": []}
def team_index():
    import concurrent.futures as _cf
    if TEAMIDX["rows"] and time.time() - TEAMIDX["t"] < 86400: return TEAMIDX["rows"]
    if TEAMIDX["t"] and time.time() - TEAMIDX["t"] < 300: return TEAMIDX["rows"]
    TEAMIDX["t"] = time.time()
    def one(slug):
        u = "%s/soccer/%s/teams?limit=200" % (GAMES_BASE, slug)
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r: data = json.loads(r.read().decode("utf-8", "replace"))
        out = []
        for sp in data.get("sports") or []:
            for lg in sp.get("leagues") or []:
                for it in lg.get("teams") or []:
                    t = it.get("team") or it
                    logo = t.get("logo") or ((t.get("logos") or [{}])[0] or {}).get("href", "")
                    if logo: out.append(({"n": _toks(t.get("displayName")), "s": _toks(t.get("shortDisplayName")), "f": _fold(t.get("displayName"))}, logo))
        return out
    rows = []
    with _cf.ThreadPoolExecutor(max_workers=8) as ex:
        for f in [ex.submit(one, s) for s, _ in SOCCER]:
            try: rows += f.result(timeout=30)
            except Exception: pass
    if rows: TEAMIDX["rows"] = rows
    return TEAMIDX["rows"]

def fill_logos(games):
    todo = [t for g in games if g.get("sport") == "soccer" for t in (g["t1"], g["t2"]) if not t.get("logo")]
    if not todo: return
    rows = team_index()
    if not rows: return
    for t in todo:
        q, f = _toks(t.get("name")), _fold(t.get("name"))
        best, bs = "", 0.0
        for k, logo in rows:
            if f and f == k["f"]: best, bs = logo, 9; break
            for c in (k["n"], k["s"]):
                if q and c and q <= c or (q and c and c <= q):
                    sc = len(q & c) / len(q | c)
                    if sc > bs: best, bs = logo, sc
        if best and bs >= 0.5: t["logo"] = best

def api_vlclog():
    try:
        with open(vlc_log_path(), "r", encoding="utf-8", errors="replace") as f: lines = f.read().replace("\r", "").split("\n")
    except OSError:
        return {"log": "", "version": APP_VERSION}
    keys = ("error", "warning", "http", "connect", "access", "cannot", "failed", "dns", "resolv")
    keep = [l for l in lines if any(k in l.lower() for k in keys)][-60:]
    return {"log": "\n".join(keep), "version": APP_VERSION}

# ---------- controle parental ----------
UNLOCK_SECS = 30 * 60
PAR_STATE = {"until": 0.0, "fails": 0, "block_until": 0.0}
CACHE = {"items": []}
DEFAULT_KW = ["adult", "adults", "adulto", "adultos", "xxx", "+18", "18+", "porn", "porno", "erotic", "erotica", "erotico", "sexo", "sex", "sexy", "hentai", "playboy", "brazzers", "for adults", "conteudo adulto"]
STRONG_NAME = ["xxx", "porn", "porno", "+18", "18+", "hentai"]

def norm(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(c)).lower()

def kw_regex(kws):
    parts = [r"(?<!\w)%s(?!\w)" % re.escape(norm(k.strip())) for k in kws if k and k.strip()]
    return re.compile("|".join(parts)) if parts else None

def par_path(): return os.path.join(os.path.dirname(store_path()), "parental.json")

def par_load():
    try:
        with open(par_path(), "r", encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}

def par_save(d):
    p = par_path()
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f)
    os.replace(p + ".tmp", p)

def pw_hash(pw, salt, iters=200000):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, iters).hex()

def par_set_password(pw):
    salt = secrets.token_bytes(16); d = par_load()
    d.update({"salt": salt.hex(), "iters": 200000, "hash": pw_hash(pw, salt)})
    par_save(d)

def par_check(pw):
    now = time.time()
    if now < PAR_STATE["block_until"]:
        raise Exception("Muitas tentativas erradas. Aguarde %d segundos." % int(PAR_STATE["block_until"] - now + 1))
    d = par_load()
    if not d.get("hash"): raise Exception("Nenhuma senha criada ainda.")
    ok = hmac.compare_digest(pw_hash(pw or "", bytes.fromhex(d["salt"]), d.get("iters", 200000)), d["hash"])
    if ok: PAR_STATE["fails"] = 0; return True
    PAR_STATE["fails"] += 1
    if PAR_STATE["fails"] >= 5:
        PAR_STATE["fails"] = 0; PAR_STATE["block_until"] = now + 60
        raise Exception("Senha incorreta. Muitas tentativas: aguarde 60 segundos.")
    raise Exception("Senha incorreta.")

def is_unlocked(): return time.time() < PAR_STATE["until"]

def filter_items(items):
    if is_unlocked(): return items, 0
    rg = kw_regex(DEFAULT_KW + list(par_load().get("keywords", [])))
    rn = kw_regex(STRONG_NAME)
    vis = [x for x in items if not ((rg and rg.search(norm(x.get("group", "")))) or (rn and rn.search(norm(x.get("name", "")))))]
    return vis, len(items) - len(vis)

def items_payload():
    vis, hidden = filter_items(CACHE["items"])
    return {"items": vis, "hidden": hidden, "unlocked": is_unlocked()}

def par_status():
    d = par_load()
    return {"has": bool(d.get("hash")), "unlocked": is_unlocked(),
            "remaining": max(0, int(PAR_STATE["until"] - time.time())), "keywords": d.get("keywords", []), "defaults": DEFAULT_KW}

def par_api(path, q):
    if path == "/api/par/status": return par_status()
    if path == "/api/par/create":
        if par_load().get("hash"): raise Exception("Já existe uma senha. Use Trocar senha.")
        pw = q.get("pass", "")
        if len(pw) < 4: raise Exception("A senha precisa ter pelo menos 4 caracteres.")
        par_set_password(pw); return {"ok": True}
    if path == "/api/par/change":
        par_check(q.get("old", ""))
        pw = q.get("new", "")
        if len(pw) < 4: raise Exception("A nova senha precisa ter pelo menos 4 caracteres.")
        par_set_password(pw); return {"ok": True}
    if path == "/api/par/unlock":
        par_check(q.get("pass", "")); PAR_STATE["until"] = time.time() + UNLOCK_SECS; return {"ok": True}
    if path == "/api/par/lock":
        PAR_STATE["until"] = 0.0; return {"ok": True}
    if path == "/api/par/keywords":
        par_check(q.get("pass", ""))
        kws = [norm(k).strip() for k in q.get("keywords", []) if isinstance(k, str) and k.strip()][:100]
        d = par_load(); d["keywords"] = kws; par_save(d); return {"ok": True, "keywords": kws}
    raise Exception("rota desconhecida")

# ---------- player embutido: proxy de streaming ----------
UA_OK = {}
HLS_URLS = ["https://cdn.jsdelivr.net/npm/hls.js@1.5.17/dist/hls.min.js", "https://unpkg.com/hls.js@1.5.17/dist/hls.min.js"]

def prox_url(u): return "/api/stream?u=" + urllib.parse.quote(u, safe="")

def rewrite_m3u8(text, base):
    out = []
    for line in text.splitlines():
        t = line.strip()
        if not t: out.append(line); continue
        if t.startswith("#"):
            line = re.sub(r'URI="([^"]+)"', lambda m: m.group(0) if m.group(1).startswith("data:") else 'URI="%s"' % prox_url(urllib.parse.urljoin(base, m.group(1))), line)
            out.append(line)
        else:
            out.append(prox_url(urllib.parse.urljoin(base, t)))
    return "\n".join(out) + "\n"

RES_CACHE = {}   # url pedida -> (url final após redirecionamentos, hora)
MAN_CACHE = {}   # url do manifesto -> (texto reescrito, hora)  (vale poucos segundos; serve para o pré-carregamento)

def upstream_open(target, rng):
    r, err = _upstream_open(RES_CACHE[target][0] if (target in RES_CACHE and time.time() - RES_CACHE[target][1] < 180) else target, rng)
    if r is None and target in RES_CACHE:
        RES_CACHE.pop(target, None)
        r, err = _upstream_open(target, rng)
    if r is not None and not rng and len(RES_CACHE) < 500:
        try:
            fin = r.geturl()
            if fin and fin != target and urllib.parse.urlparse(fin).path.lower().endswith(".m3u8"): RES_CACHE[target] = (fin, time.time())
        except Exception: pass
    return r, err

def _upstream_open(target, rng):
    host = urllib.parse.urlparse(target).netloc
    uas = list(USER_AGENTS)
    if host in UA_OK: uas = [UA_OK[host]] + [x for x in uas if x != UA_OK[host]]
    last = None
    for ua in uas:
        hdrs = {"User-Agent": ua, "Accept": "*/*"}
        if rng: hdrs["Range"] = rng
        try:
            r = urllib.request.urlopen(urllib.request.Request(target, headers=hdrs), timeout=12)
            UA_OK[host] = ua
            return r, None
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404, 406, 458): continue
            return None, e
        except Exception as e:
            return None, e
    return None, last

def api_diag(url):
    last = None
    for ua in USER_AGENTS:
        last = probe(url, ua)
        if last["err"] or probe_ok(last): break
        if last["status"] not in (400, 401, 403, 404, 406, 458): break
    if last["err"] or not probe_ok(last): return {"text": explain(last), "reachable": False}
    return {"text": "O servidor respondeu normalmente, mas o navegador não conseguiu reproduzir este vídeo. Isso é comum com formatos HEVC/H.265, áudio AC3/DTS ou contêineres incomuns. Use o player externo (VLC, por exemplo).", "reachable": True}

EPG_CACHE = {}
def _b64(t):
    import base64
    try: return base64.b64decode(t).decode("utf-8", "replace")
    except Exception: return t or ""

def epg_one(host, user, pw, sid):
    key = (host, sid); now = time.time(); c = EPG_CACHE.get(key)
    if c and now - c[0] < 300: return c[1]
    u = "%s/player_api.php?username=%s&password=%s&action=get_short_epg&stream_id=%s&limit=3" % (host.rstrip("/"), urllib.parse.quote(user), urllib.parse.quote(pw), urllib.parse.quote(str(sid)))
    res = []
    try:
        j = json.loads(http_get(u, 12))
        for e in (j.get("epg_listings") or []) if isinstance(j, dict) else []:
            try: st = int(any_str(e.get("start_timestamp"))); en = int(any_str(e.get("stop_timestamp")))
            except ValueError: continue
            if en < now: continue
            res.append({"t": _b64(e.get("title", "")), "d": _b64(e.get("description", ""))[:300], "s": st, "e": en})
        res.sort(key=lambda x: x["s"])
    except Exception: res = []
    EPG_CACHE[key] = (now, res)
    return res

def api_epg(host, user, pw, ids):
    ids = [str(i) for i in ids][:60]; out = {}
    lock = threading.Lock()
    def work(i):
        r = epg_one(host, user, pw, i)
        with lock: out[i] = r
    ths = [threading.Thread(target=work, args=(i,)) for i in ids]
    for t in ths: t.start()
    for t in ths: t.join(20)
    return {"epg": out, "now": int(time.time())}

def hls_js():
    for p in (os.path.join(HERE, "hls.min.js"), os.path.join(os.path.dirname(store_path()), "hls.min.js")):
        try:
            with open(p, "rb") as f:
                d = f.read()
            if len(d) > 50000: return d
        except OSError: pass
    for u in HLS_URLS:
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r: d = r.read()
            if len(d) > 50000 and b"Hls" in d:
                with open(os.path.join(os.path.dirname(store_path()), "hls.min.js"), "wb") as f: f.write(d)
                return d
        except Exception: continue
    return None

# ---------- servidor ----------
def open_url(u):
    try: webbrowser.open(u)
    except Exception: pass

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str): body = body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def static(self, name, ctype):
        try:
            with open(os.path.join(HERE, name), "rb") as f: self.send(200, f.read(), ctype)
        except OSError:
            if name == "ui.html":
                msg = ("<meta charset=utf-8><body style='font:16px system-ui;padding:40px;background:#000a1c;color:#eee'>"
                       "<h2>Arquivos do app não encontrados</h2><p>O arquivo <b>ui.html</b> não existe em:<br><code>%s</code></p>"
                       "<p>Extraia <b>todos</b> os arquivos do zip para a mesma pasta (não abra de dentro do zip) e abra "
                       "<b>Iniciar KGG Iptv.bat</b> de novo. Se você acabou de substituir a pasta, rode "
                       "<b>Encerrar KGG Iptv.bat</b> primeiro.</p>" % HERE)
                self.send(500, msg, "text/html; charset=utf-8")
            else: self.send(404, b"", "text/plain")
    def stream(self, target, pf=False):
        if not target.lower().startswith(("http://", "https://")): return self.send(400, "URL inválida", "text/plain; charset=utf-8")
        rng = self.headers.get("Range")
        mc = MAN_CACHE.pop(target, None) if not pf else None
        if mc and not rng and time.time() - mc[1] < 4:
            return self.send(200, mc[0], "application/vnd.apple.mpegurl")
        r, err = upstream_open(target, rng)
        if r is None:
            if isinstance(err, urllib.error.HTTPError):
                return self.send(err.code, "Servidor de origem respondeu HTTP %d" % err.code, "text/plain; charset=utf-8")
            return self.send(502, "Falha de conexão: %s" % getattr(err, "reason", err), "text/plain; charset=utf-8")
        try:
            ctype = r.headers.get("Content-Type", "")
            final = r.geturl()
            if urllib.parse.urlparse(final).path.lower().endswith(".m3u8") or "mpegurl" in ctype.lower():
                txt = r.read(3000000).decode("utf-8", "replace")
                out = rewrite_m3u8(txt, final)
                if pf and not rng:
                    if len(MAN_CACHE) > 60: MAN_CACHE.clear()
                    MAN_CACHE[target] = (out, time.time())
                return self.send(200, out, "application/vnd.apple.mpegurl")
            self.send_response(r.status)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            cl, cr = r.headers.get("Content-Length"), r.headers.get("Content-Range")
            if cl: self.send_header("Content-Length", cl)
            else: self.send_header("Connection", "close"); self.close_connection = True
            if cr: self.send_header("Content-Range", cr)
            self.send_header("Accept-Ranges", "bytes" if (cr or r.headers.get("Accept-Ranges")) else "none")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            while True:
                chunk = r.read(65536)
                if not chunk: break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            self.close_connection = True
        finally:
            try: r.close()
            except Exception: pass

    def handle_any(self, method):
        path = urllib.parse.urlparse(self.path).path
        # proteção: só aceita requisições feitas pela própria página do app (evita sites externos usarem o app)
        port = self.server.server_address[1]
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        origin = self.headers.get("Origin")
        if host not in ("127.0.0.1", "localhost") or (origin and origin not in ("http://127.0.0.1:%d" % port, "http://localhost:%d" % port)) \
                or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send(403, "acesso negado", "text/plain; charset=utf-8")
        if method == "GET" and path == "/api/stream":
            t = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("u", [""])[0]
            return self.stream(t, urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("pf", [""])[0] == "1")
        if method == "GET" and path == "/hls.js":
            d = hls_js()
            if d is None: return self.send(502, "não foi possível obter o hls.js", "text/plain; charset=utf-8")
            return self.send(200, d, "application/javascript; charset=utf-8")
        body = b""
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n) if n else b""
        if method == "GET" and path == "/": return self.static("ui.html", "text/html; charset=utf-8")
        if path == "/icon.png": return self.static("icon.png", "image/png")
        if path == "/banner.jpg": return self.static("banner.jpg", "image/jpeg")
        if path == "/api/ping": return self.send(200, "iptvplayer|%s|%s" % (APP_VERSION, HERE), "text/plain")
        if path == "/api/vlclog": return self.send(200, api_vlclog())
        if path == "/api/store":
            with store_lock:
                if method == "POST":
                    try: json.loads(body)
                    except Exception: return self.send(400, {"error": "json inválido"})
                    p = store_path()
                    with open(p + ".tmp", "wb") as f: f.write(body)
                    os.replace(p + ".tmp", p)
                    return self.send(200, {"ok": True})
                try:
                    with open(store_path(), "rb") as f: return self.send(200, f.read())
                except OSError: return self.send(200, "{}")
        try: q = json.loads(body or b"{}")
        except Exception: q = {}
        try:
            if path == "/api/load":
                host_used = None
                if q.get("type") == "xtream": items, host_used = xtream_any(q.get("host", ""), q.get("user", ""), q.get("pass", ""))
                else:
                    sp = split_getphp(q.get("url", ""))
                    if sp:                                  # link get.php = conta Xtream: usa a API (traz séries e categorias completas)
                        try: items, host_used = xtream_any(*sp); q["_conv"] = sp
                        except Exception: items = parse_m3u(http_get(q.get("url", ""), 180))
                    else: items = parse_m3u(http_get(q.get("url", ""), 180))
                if not items: return self.send(200, {"error": "nenhum item encontrado (lista vazia ou login recusado)"})
                CACHE["items"] = items
                pl = items_payload()
                if host_used: pl["host"] = host_used
                if q.get("_conv"): pl["conv"] = {"host": q["_conv"][0] if host_used is None else host_used, "user": q["_conv"][1], "pass": q["_conv"][2]}
                return self.send(200, pl)
            if path == "/api/items":
                if not CACHE["items"]: return self.send(200, {"error": "nenhuma playlist carregada"})
                return self.send(200, items_payload())
            if path.startswith("/api/par/"): return self.send(200, par_api(path, q))
            if path == "/api/series":
                se, inf = series_info(q.get("host", ""), q.get("user", ""), q.get("pass", ""), q.get("id", ""))
                return self.send(200, {"seasons": se, "info": inf})
            if path == "/api/games":
                try: return self.send(200, api_games(q.get("date", ""), q.get("tz", 0), str(q.get("force", "")) in ("1", "true")))
                except Exception as e: return self.send(200, {"error": str(e)})
            if path == "/api/vodinfo":
                try: return self.send(200, {"info": vod_info(q.get("host", ""), q.get("user", ""), q.get("pass", ""), q.get("id", ""))})
                except Exception: return self.send(200, {"info": meta_of(None)})
            if path == "/api/epg": return self.send(200, api_epg(q.get("host", ""), q.get("user", ""), q.get("pass", ""), q.get("ids", [])))
            if path == "/api/account": return self.send(200, account(q.get("host", ""), q.get("user", ""), q.get("pass", "")))
            if path == "/api/play": return self.send(200, api_play(q))
            if path == "/api/diag": return self.send(200, api_diag(q.get("url", "")))
            if path == "/api/player": return self.send(200, {"path": find_player(q.get("player", ""))})
            if path == "/api/players": return self.send(200, {"players": detect_players(q.get("custom"))})
            if path == "/api/browse": return self.send(200, api_browse())
            if path == "/api/installvlc":
                if not IS_WIN: return self.send(200, {"error": "disponível apenas no Windows"})
                subprocess.Popen('start "Instalar VLC" cmd /k winget install -e --id VideoLAN.VLC --accept-package-agreements --accept-source-agreements', shell=True)
                return self.send(200, {"msg": "Instalador aberto numa janela do terminal"})
            if path == "/api/openvlcsite":
                open_url("https://www.videolan.org/vlc/"); return self.send(200, {"msg": "Site do VLC aberto no navegador"})
            if path == "/api/quit":
                self.send(200, {"msg": "Encerrando"}); threading.Timer(0.3, lambda: os._exit(0)).start(); return
        except Exception as e:
            return self.send(200, {"error": str(e)})
        self.send(404, b"", "text/plain")
    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")

class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    # No Windows, SO_REUSEADDR permitiria duas instâncias na mesma porta; em Linux/macOS é necessário por causa do TIME_WAIT.
    allow_reuse_address = not IS_WIN

def ping_info():
    try:
        with urllib.request.urlopen("http://%s:%d/api/ping" % FIXED, timeout=2) as r: t = r.read().decode("utf-8", "replace")
        return t if t.startswith("iptvplayer") else None
    except Exception: return None

def main():
    srv, addr = None, "http://%s:%d" % FIXED
    try: srv = Server(FIXED, H)
    except OSError:
        info = ping_info()
        if info is not None:
            parts = info.split("|")
            same = len(parts) >= 3 and parts[1] == APP_VERSION and os.path.normcase(parts[2]) == os.path.normcase(HERE)
            if same:
                open_url(addr); return
            # há uma cópia antiga (ou de outra pasta) rodando em segundo plano: encerra e assume a porta
            try: urllib.request.urlopen(urllib.request.Request(addr + "/api/quit", data=b"{}", method="POST"), timeout=3).read()
            except Exception: pass
            for _ in range(24):
                time.sleep(0.25)
                try: srv = Server(FIXED, H); break
                except OSError: continue
        if srv is None:
            srv = Server(("127.0.0.1", 0), H); addr = "http://127.0.0.1:%d" % srv.server_address[1]
    if not os.environ.get("NO_OPEN"): threading.Timer(0.4, lambda: open_url(addr)).start()
    srv.serve_forever()

if __name__ == "__main__":
    main()
