from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from cerebro import (
    adicionar_variacao_ultima,
    carregar_memoria,
    corrigir_ultima,
    definir_nome,
    ensinar_resposta,
    obter_nome,
    responder,
    salvar_fato,
)

Window.softinput_mode = "below_target"
Window.clearcolor = (0.94, 0.94, 0.95, 1)


class ChatDessi(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.dados = carregar_memoria()
        self.pergunta_pendente = None

        topo = BoxLayout(size_hint_y=None, height=dp(52), padding=[dp(14), dp(8)])
        self._pintar(topo, (0.87, 0.88, 0.90, 1))
        self.titulo = Label(
            text=obter_nome(self.dados),
            color=(0.10, 0.11, 0.13, 1),
            font_size=sp(18),
            bold=True,
            halign="left",
            valign="middle",
        )
        self.titulo.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        self.status = Label(
            text=self._texto_status(),
            color=(0.32, 0.35, 0.40, 1),
            font_size=sp(12),
            halign="right",
            valign="middle",
        )
        self.status.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        topo.add_widget(self.titulo)
        topo.add_widget(self.status)
        self.add_widget(topo)

        atalhos = BoxLayout(
            size_hint_y=None,
            height=dp(42),
            padding=[dp(10), dp(4)],
            spacing=dp(6),
        )
        self._pintar(atalhos, (0.91, 0.92, 0.93, 1))
        for rotulo, modelo in (
            ("/fato", "/fato chave = valor"),
            ("/mais", "/mais "),
            ("/corrigir", "/corrigir "),
            ("/nome", "/nome "),
            ("Limpar", None),
        ):
            btn = Button(
                text=rotulo,
                font_size=sp(12),
                background_normal="",
                background_color=(0.82, 0.84, 0.87, 1),
                color=(0.12, 0.13, 0.16, 1),
            )
            if modelo is None:
                btn.bind(on_release=self.limpar_tela)
            else:
                btn.bind(on_release=lambda _, m=modelo: self.preencher(m))
            atalhos.add_widget(btn)
        self.add_widget(atalhos)

        self.scroll = ScrollView()
        self.mensagens = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=dp(12),
            spacing=dp(8),
        )
        self.mensagens.bind(minimum_height=self.mensagens.setter("height"))
        self.scroll.add_widget(self.mensagens)
        self.add_widget(self.scroll)

        barra = BoxLayout(
            size_hint_y=None,
            height=dp(58),
            padding=[dp(10), dp(8)],
            spacing=dp(8),
        )
        self._pintar(barra, (0.87, 0.88, 0.90, 1))
        self.entrada = TextInput(
            hint_text="Escreve aqui...",
            multiline=False,
            font_size=sp(15),
            background_normal="",
            background_active="",
            background_color=(1, 1, 1, 1),
            foreground_color=(0.10, 0.11, 0.13, 1),
            hint_text_color=(0.48, 0.50, 0.55, 1),
            cursor_color=(0.15, 0.38, 0.85, 1),
            padding=[dp(12), dp(10), dp(12), dp(10)],
        )
        self.entrada.bind(on_text_validate=self.enviar)
        botao = Button(
            text="Enviar",
            size_hint_x=0.26,
            font_size=sp(15),
            bold=True,
            background_normal="",
            background_color=(0.16, 0.42, 0.86, 1),
            color=(1, 1, 1, 1),
        )
        botao.bind(on_release=self.enviar)
        barra.add_widget(self.entrada)
        barra.add_widget(botao)
        self.add_widget(barra)

        self.escrever(self.nome_atual(), "pronto. Manda papo, conta ou usa os botoes.")

    def nome_atual(self):
        return obter_nome(self.dados)

    def _pintar(self, widget, cor):
        with widget.canvas.before:
            Color(*cor)
            rect = Rectangle(pos=widget.pos, size=widget.size)
        widget.bind(
            pos=lambda inst, p: setattr(rect, "pos", p),
            size=lambda inst, s: setattr(rect, "size", s),
        )

    def _texto_status(self):
        fatos = len(self.dados.get("fatos", {}))
        respostas = len(self.dados.get("respostas", []))
        return f"{respostas} assuntos | {fatos} fatos"

    def atualizar_status(self):
        self.titulo.text = self.nome_atual()
        self.status.text = self._texto_status()

    def preencher(self, modelo):
        self.entrada.text = modelo
        self.entrada.focus = True

    def limpar_tela(self, *_):
        self.mensagens.clear_widgets()
        self.pergunta_pendente = None
        self.escrever(self.nome_atual(), "tela limpa. O memoria.json continua intacto.")

    def escrever(self, autor, texto):
        eh_voce = autor == "Voce"
        cor_fundo = (0.83, 0.89, 0.98, 1) if eh_voce else (1, 1, 1, 1)

        caixa = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(12), dp(8)],
        )
        self._pintar(caixa, cor_fundo)

        lbl = Label(
            text=f"{autor}: {texto}",
            color=(0.10, 0.11, 0.13, 1),
            font_size=sp(15),
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        lbl.bind(
            width=lambda inst, w: setattr(inst, "text_size", (w, None)),
            texture_size=lambda inst, ts: (
                setattr(inst, "height", ts[1]),
                setattr(caixa, "height", ts[1] + dp(16)),
            ),
        )
        caixa.add_widget(lbl)
        self.mensagens.add_widget(caixa)
        self.scroll.scroll_y = 0

    def enviar(self, *_):
        texto = self.entrada.text.strip()
        self.entrada.text = ""
        if not texto:
            return

        self.escrever("Voce", texto)
        baixo = texto.lower()

        if baixo.startswith("/"):
            self.pergunta_pendente = None

            if baixo.startswith("/nome "):
                if definir_nome(self.dados, texto[6:]):
                    self.atualizar_status()
                    self.escrever(self.nome_atual(), f"agora me chamo {self.nome_atual()}.")
                else:
                    self.escrever(self.nome_atual(), "usa assim -> /nome MeuBot")
                self.entrada.focus = True
                return

            if baixo.startswith("/fato "):
                conteudo = texto[6:]
                if "=" not in conteudo:
                    self.escrever(self.nome_atual(), "usa assim -> /fato carro = fusca rebaixado")
                    self.entrada.focus = True
                    return
                chave, valor = conteudo.split("=", 1)
                if salvar_fato(self.dados, chave, valor):
                    self.atualizar_status()
                    self.escrever(self.nome_atual(), "anotei isso.")
                else:
                    self.escrever(self.nome_atual(), "faltou o nome do fato.")
                self.entrada.focus = True
                return

            if baixo.startswith("/mais "):
                if adicionar_variacao_ultima(self.dados, texto[6:]):
                    self.atualizar_status()
                    self.escrever(self.nome_atual(), "adicionei outra opcao pro mesmo assunto.")
                else:
                    self.escrever(self.nome_atual(), "primeiro me faz responder algo salvo.")
                self.entrada.focus = True
                return

            if baixo.startswith("/corrigir "):
                if corrigir_ultima(self.dados, texto[10:]):
                    self.atualizar_status()
                    self.escrever(self.nome_atual(), "salvei a correcao.")
                else:
                    self.escrever(self.nome_atual(), "nao achei nada recente pra corrigir.")
                self.entrada.focus = True
                return

            self.escrever(self.nome_atual(), "usa /fato, /mais, /corrigir ou /nome.")
            self.entrada.focus = True
            return

        if self.pergunta_pendente is not None:
            ensinar_resposta(self.dados, self.pergunta_pendente, texto)
            self.pergunta_pendente = None
            self.atualizar_status()
            self.escrever(self.nome_atual(), "salvei no memoria.json.")
            self.entrada.focus = True
            return

        resposta = responder(self.dados, texto)
        if resposta:
            self.escrever(self.nome_atual(), resposta)
            self.entrada.focus = True
            return

        self.pergunta_pendente = texto
        self.escrever(self.nome_atual(), "nao sei ainda. Manda a resposta na proxima mensagem.")
        self.entrada.focus = True


class DessiApp(App):
    def build(self):
        return ChatDessi()


if __name__ == "__main__":
    DessiApp().run()