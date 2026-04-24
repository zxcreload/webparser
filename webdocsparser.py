import os, shutil, requests, time, sys, json
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

K = 'sk-ant-f8sN82QD4jbmVoamFpJxSNprLwgeH9fIUsohbEDr'
M = 'claude-haiku-4.5'
U = 'https://orproject.online/v1/messages'

class Parser:
    def __init__(self, b, w="work", l="russian"):
        self.b = b.split('#')[0].rstrip('/')
        self.w = os.path.abspath(w)
        self.r = os.path.join(self.w, 'raw')
        self.s = os.path.join(self.w, 'success')
        self.l = l
        self.u = set()
        self.f = set()
        self.d = []
        # Determine root path for broader matching (e.g., /docs/)
        p_obj = urlparse(self.b)
        self.root_path = '/'.join(p_obj.path.split('/')[:2]) if '/docs' in p_obj.path else p_obj.path
        self.domain = p_obj.netloc
        
        for d in [self.r, self.s]:
            if os.path.exists(d): shutil.rmtree(d)
            os.makedirs(d, exist_ok=True)

    def log(self, c, m=""):
        sys.stdout.write(f"\r[{c}] {m[:70]:<70}")
        sys.stdout.flush()

    def get_h(self):
        return {"Authorization": f"Bearer {K}", "x-api-key": K, "content-type": "application/json", "anthropic-version": "2023-06-01"}

    def dl(self, u, rt=False):
        try:
            h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            r = requests.get(u, headers=h, timeout=10)
            r.encoding = 'utf-8'
            r.raise_for_status()
            p = urlparse(u).path.strip('/')
            fn = p.replace('/', '_') or 'index'
            fp = os.path.join(self.r, fn + '.txt')
            s = BeautifulSoup(r.text, 'html.parser')
            for tag in s(['nav', 'footer', 'script', 'style', 'aside']): tag.decompose()
            mc = s.find('main') or s.find('article') or s.find('div', class_='content') or s.body
            t = mc.get_text('\n', strip=True) if mc else s.get_text('\n', strip=True)
            if not t.strip(): return None, s
            with open(fp, 'w', encoding='utf-8') as f: f.write(t)
            self.log(200, u)
            return fp, s
        except:
            self.log(401, u)
            if not rt: self.f.add(u)
            return None, None

    def rec(self, u):
        if u in self.u: return
        self.u.add(u)
        fp, s = self.dl(u)
        if fp: self.d.append(fp)
        if s:
            for a in s.find_all(['a', 'button'], href=True):
                l = urljoin(u, a['href']).split('#')[0].rstrip('/')
                lp = urlparse(l)
                # Broad matching: same domain and starts with root path (e.g., /docs)
                if lp.netloc == self.domain and lp.path.startswith(self.root_path) and l not in self.u:
                    self.rec(l)

    def ai(self, fp):
        try:
            with open(fp, 'r', encoding='utf-8') as f: t = f.read()
            if not t.strip(): return None
            p = f"TASK: Extract core technical info. RULES: NO greetings, NO introductions, NO 'I am Claude', NO code blocks, NO tables, NO separators, NO water. Use '#' for categories ONLY. Language: {self.l}. Output ONLY the technical content."
            d = {'model': M, 'max_tokens': 4096, 'messages': [{'role': 'user', 'content': f"{p}\n\nCONTENT:\n{t[:12000]}"}]}
            time.sleep(7.5)
            r = requests.post(U, headers=self.get_h(), json=d, timeout=60)
            r.raise_for_status()
            j = r.json()
            at = ""
            if 'content' in j: at = j['content'][0].get('text', '')
            elif 'choices' in j: at = j['choices'][0]['message']['content']
            if at:
                on = os.path.basename(fp).replace('.txt', '.md')
                op = os.path.join(self.s, on)
                with open(op, 'w', encoding='utf-8') as f: f.write(at.strip())
                self.log(201, on)
                return op
        except:
            self.log(500, os.path.basename(fp))
            return None

    def run(self, o="readyfile"):
        self.log(100, self.b)
        self.rec(self.b)
        while self.f:
            curr = list(self.f)
            self.f.clear()
            for u in curr:
                fp, _ = self.dl(u, True)
                if fp: self.d.append(fp)
        
        q = self.d[:]
        pr = []
        while q:
            fp = q.pop(0)
            res = self.ai(fp)
            if res: pr.append(res)
            else: q.append(fp); time.sleep(10)
        
        fp = os.path.join(self.w, f"{o}.md")
        with open(fp, 'w', encoding='utf-8') as out:
            for f in sorted(pr):
                with open(f, 'r', encoding='utf-8') as i: out.write(f"# {os.path.basename(f)}\n{i.read()}\n\n")
        print(f"\n[400] {fp}")
        return fp

if __name__ == "__main__":
    u = sys.argv[1] if len(sys.argv) > 1 else input("URL: ").strip()
    if not u: sys.exit(0)
    o = sys.argv[2] if len(sys.argv) > 2 else "readyfile"
    Parser(u).run(o)
