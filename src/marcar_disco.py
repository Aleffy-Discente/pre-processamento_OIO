"""Janela para marcar o disco optico a mao (Tkinter; o OpenCV instalado nao abre janelas).

`Session` guarda as marcas e a posicao, sem tela, e por isso e testavel; `Window` so desenha e le teclas.
A tela nunca mostra o nome do arquivo: no REFUGE, o nome revela o rotulo.
"""
from __future__ import annotations

import time

import cv2
import numpy as np
import pandas as pd

from .disco_teto import read_marks, save_marks

AJUDA = ('Enter aceita o circulo   |   2 cliques corrigem: centro, depois borda de CIMA ou de BAIXO   |   '
         'S = sem disco   |   Delete exclui a foto   |   Backspace volta   |   Esc sai')


def fit_scale(shape, width, height) -> float:
    """Pixels da tela por pixel da imagem, para a foto caber inteira."""
    return min(width / shape[1], height / shape[0])


def to_original(x, y, scale):
    return x / scale, y / scale


def to_screen(x, y, scale):
    return round(x * scale), round(y * scale)


def circle_from_clicks(center, edge):
    """(cx, cy, raio) a partir do centro e da borda de cima ou de baixo; None se o 2o clique nao serve."""
    dx, dy = abs(edge[0] - center[0]), abs(edge[1] - center[1])
    if dy < 2 or dx > dy:                                    # borda do lado ou clique duplo no centro
        return None
    return float(center[0]), float(center[1]), float(dy)


class Session:
    """items: image_id, base, path, na ordem de marcacao. suggestions: image_id -> cx, cy, raio."""

    def __init__(self, items, suggestions, path):
        self.items, self.suggestions, self.path = items.reset_index(drop=True), suggestions, path
        self.marks = {r['image_id']: r for r in read_marks(path).to_dict('records')}
        self.times = []
        self.position = self._next_open()

    def _next_open(self):
        return next((i for i, x in enumerate(self.items.image_id) if x not in self.marks), len(self.items))

    @property
    def done(self):
        return sum(x in self.marks for x in self.items.image_id)

    @property
    def finished(self):
        return self.position >= len(self.items)

    @property
    def item(self):
        return self.items.iloc[self.position]

    def circle(self):
        """(cx, cy, raio) a mostrar: a marca ja feita ou a sugestao do detector."""
        m = self.marks.get(self.item.image_id)
        s = m if m and m['situacao'] == 'marcado' else self.suggestions.loc[self.item.image_id]
        return float(s['cx']), float(s['cy']), float(s['raio'])

    def record(self, circle=None, seconds=None):
        """Grava a foto atual e vai para a proxima sem marca. circle = correcao; None aceita o que esta na tela."""
        old = self.marks.get(self.item.image_id)
        if circle is not None:
            origin = 'corrigido'
        else:
            origin = old['origem'] if old and old['situacao'] == 'marcado' else 'aceito'
        cx, cy, r = (round(v, 2) for v in (circle or self.circle()))
        self._save(dict(cx=cx, cy=cy, raio=r, situacao='marcado', origem=origin), seconds)

    def record_none(self, seconds=None):
        """Nao da para localizar o disco."""
        self._save(dict(cx=np.nan, cy=np.nan, raio=np.nan, situacao='sem_disco', origem=''), seconds)

    def _save(self, values, seconds):
        item = self.item
        new = {**self.marks, item.image_id: dict(image_id=item.image_id, base=item.base, **values)}
        save_marks(self.path, pd.DataFrame(new.values()))    # se falhar, a tela nao avanca
        self.marks = new
        if seconds is not None:
            self.times.append(seconds)
        self.position = self._next_open()

    def exclude(self, seconds=None):
        """Tira a foto do estudo. Nao apaga o arquivo; voltar e marcar de novo desfaz."""
        self._save(dict(cx=np.nan, cy=np.nan, raio=np.nan, situacao='excluida', origem=''), seconds)

    def back(self):
        self.position = max(0, self.position - 1)

    def progress(self) -> str:
        text = f'{self.done} de {len(self.items)}'
        if self.times:
            pace = float(np.median(self.times))              # a mediana ignora pausas
            text += f'   |   {pace:.1f} s por foto   |   faltam cerca de {(len(self.items) - self.done) * pace / 60:.0f} min'
        return text


class Window:
    def __init__(self, session):
        import tkinter as tk
        self.tk, self.s = tk, session
        self.root = tk.Tk()
        self.root.title('Marcar o disco optico')
        self.width = self.root.winfo_screenwidth() - 40
        self.height = self.root.winfo_screenheight() - 190   # barras do Windows e as duas linhas de texto
        self.status = tk.Label(self.root, font=('Segoe UI', 12))
        self.status.pack()
        self.canvas = tk.Canvas(self.root, bg='black', highlightthickness=0, cursor='crosshair')
        self.canvas.pack()
        self.message = tk.Label(self.root, text=AJUDA, font=('Segoe UI', 10))
        self.message.pack()
        tk.Button(self.root, text='Excluir foto do estudo (Delete)', fg='red', takefocus=0,
                  command=self.exclude).place(relx=1.0, x=-10, y=2, anchor='ne')
        self.down = set()
        self.canvas.bind('<Button-1>', self.click)
        self.root.bind('<KeyPress>', self.key)
        self.root.bind('<KeyRelease>', lambda e: self.down.discard(e.keysym))
        self.root.bind('<FocusOut>', lambda e: self.down.clear())
        self.show()

    def show(self):
        from .data import read_rgb
        self.center, self.fixed = None, None
        self.message.config(text=AJUDA, fg='black')
        self.status.config(text=self.s.progress())
        self.canvas.delete('all')
        if self.s.finished:
            self.canvas.config(width=700, height=200)
            self.canvas.create_text(350, 100, fill='white', font=('Segoe UI', 16),
                                    text='Tudo marcado. Esc sai; Backspace volta para rever.')
            return
        rgb = read_rgb(self.s.item.path)
        self.scale = fit_scale(rgb.shape, self.width, self.height)
        w, h = to_screen(rgb.shape[1], rgb.shape[0], self.scale)
        small = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA if self.scale < 1 else cv2.INTER_LINEAR)
        self.photo = self.tk.PhotoImage(data=cv2.imencode('.png', small[..., ::-1])[1].tobytes(), format='png')
        self.canvas.config(width=w, height=h)
        self.canvas.create_image(0, 0, anchor='nw', image=self.photo)
        self.draw(self.s.circle(), '#00ff00')
        mark = self.s.marks.get(self.s.item.image_id)
        if mark:
            text = {'sem_disco': 'sem disco localizavel', 'excluida': 'EXCLUIDA'}.get(mark['situacao'], 'circulo da tela')
            self.message.config(text=f'Ja marcada: {text}. Marcar de novo substitui.   |   {AJUDA}')
        self.started = time.perf_counter()

    def draw(self, circle, color):
        self.canvas.delete('mark')
        x, y = to_screen(circle[0], circle[1], self.scale)
        r = circle[2] * self.scale
        self.canvas.create_oval(x - r, y - r, x + r, y + r, outline=color, width=2, tags='mark')
        self.canvas.create_line(x - 5, y, x + 5, y, fill=color, tags='mark')
        self.canvas.create_line(x, y - 5, x, y + 5, fill=color, tags='mark')

    def click(self, event):
        if self.s.finished:
            return
        point = to_original(event.x, event.y, self.scale)
        if self.center is None:
            self.center, self.fixed = point, None
            self.draw((*point, 0), '#ffff00')
            self.message.config(text='Agora clique na borda de CIMA ou de BAIXO do disco.', fg='black')
            return
        circle = circle_from_clicks(self.center, point)
        if circle is None:
            self.message.config(text='Clique na borda de CIMA ou de BAIXO, nao do lado.', fg='red')
            return
        self.center, self.fixed = None, circle
        self.draw(circle, '#ffff00')
        self.message.config(text='Enter confirma a correcao; clique de novo no centro para refazer.', fg='black')

    def exclude(self):
        if not self.s.finished:
            self.commit(self.s.exclude, time.perf_counter() - self.started)

    def commit(self, action, *args):
        """Grava e mostra a proxima; se o CSV estiver travado, fica na mesma foto."""
        try:
            action(*args)
        except OSError as e:
            self.message.config(text=f'NAO gravou ({e.strerror}). Feche o CSV se estiver aberto e tente de novo.',
                                fg='red')
            return
        self.show()

    def key(self, event):
        if event.keysym in self.down:                        # tecla presa nao aceita varias fotos
            return
        self.down.add(event.keysym)
        name = event.keysym.lower()
        if name == 'escape':
            self.root.destroy()
        elif name == 'backspace':
            self.s.back()
            self.show()
        elif name == 'delete':
            self.exclude()
        elif name in ('return', 'kp_enter', 's') and not self.s.finished:
            if name != 's' and self.center is not None:
                self.message.config(text='Falta a borda: clique em CIMA ou em BAIXO do disco.', fg='red')
                return
            seconds = time.perf_counter() - self.started
            if name == 's':
                self.commit(self.s.record_none, seconds)
            else:
                self.commit(self.s.record, self.fixed, seconds)


def open_window(items, suggestions, path):
    """Abre a janela e volta quando a pessoa sai. Tudo ja esta gravado."""
    session = Session(items, suggestions, path)
    Window(session).root.mainloop()
    return session
