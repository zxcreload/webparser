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
        for d in [self.r, self.s]:
            if os.path.exists(d): shutil.rmtree(d)
            os.makedirs(d, exist_ok=True)

    def log(self, c, m=""):
        sys.stdout.write(f"\r[{c}] {m[:60]:<60}")
        sys.stdout.flush()

    def get_h(self):
        return {"Authorization": f"Bearer {K}", "x-api-key": K, "content-type": "application/json", "anthropic-version": "2023-06-01"}

    def dl(self, u, rt=False):
        try:
            h = {'User-Agent': 'Mozilla/5.0'}
            r = requests.get(u, headers=h, timeout=10)
            r.raise_for_status()
            p = urlparse(u).path.strip('/')
            fn = p.replace('/', '_') or 'index'
            fp = os.path.join(self.r, fn + '.txt')
            s = BeautifulSoup(r.text, 'html.parser')
            mc = s.find('main') or s.find('article') or s.body
            t = mc.get_text('\n') if mc else s.get_text('\n')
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
        if fp:
            self.d.append(fp)
            if s:
                for a in s.find_all('a', href=True):
                    l = urljoin(u, a['href']).split('#')[0].rstrip('/')
                    if l.startswith(self.b) and l not in self.u: self.rec(l)

    def ai(self, fp):
        try:
            with open(fp, 'r', encoding='utf-8') as f: t = f.read()
            if not t.strip(): return None
            p = f"Extract core technical info only. No water, no code blocks, no tables, no separators. Use '#' for categories only. Language: {self.l}."
            d = {'model': M, 'max_tokens': 4096, 'messages': [{'role': 'user', 'content': f"{p}\n\n{t[:12000]}"}]}
            r = requests.post(U, headers=self.get_h(), json=d, timeout=60)
            r.raise_for_status()
            j = r.json()
            at = ""
            if 'content' in j: at = j['content'][0].get('text', '')
            elif 'choices' in j: at = j['choices'][0]['message']['content']
            if at:
                on = os.path.basename(fp).replace('.txt', '.md')
                op = os.path.join(self.s, on)
                with open(op, 'w', encoding='utf-8') as f: f.write(at)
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
            else: q.append(fp); time.sleep(5)
        
        fp = os.path.join(self.w, f"{o}.md")
        with open(fp, 'w', encoding='utf-8') as out:
            for f in sorted(pr):
                with open(f, 'r', encoding='utf-8') as i: out.write(f"# {os.path.basename(f)}\n{i.read()}\n\n")
        print(f"\n[400] {fp}")
        return fp

if __name__ == "__main__":
    if len(sys.argv) < 2: print("Usage: python webdocsparser.py <url> [output]"); sys.exit(1)
    p = Parser(sys.argv[1])
    p.run(sys.argv[2] if len(sys.argv) > 2 else "readyfile")
