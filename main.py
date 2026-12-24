import os
import hashlib
import hmac
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.label import Label

def gerar_chaves(senha: str, salt: bytes):
    material = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), salt, 480000, dklen=64)
    return material[:32], material[32:]

def xor_stream(dados: bytes, chave_enc: bytes, nonce: bytes) -> bytes:
    saida = bytearray()
    contador = 0
    for i in range(0, len(dados), 32):
        bloco = hashlib.sha256(chave_enc + nonce + contador.to_bytes(8, "big")).digest()
        parte = dados[i:i+32]
        saida.extend(b ^ k for b, k in zip(parte, bloco))
        contador += 1
    return bytes(saida)

def criptografar_texto(texto: str, senha: str) -> bytes:
    salt = os.urandom(16)
    nonce = os.urandom(16)
    chave_enc, chave_mac = gerar_chaves(senha, salt)
    ciphertext = xor_stream(texto.encode("utf-8"), chave_enc, nonce)
    tag = hmac.new(chave_mac, salt + nonce + ciphertext, hashlib.sha256).digest()
    return b"CRP2" + salt + nonce + tag + ciphertext

def descriptografar_bytes(conteudo: bytes, senha: str) -> str:
    if not conteudo.startswith(b"CRP2") or len(conteudo) < 68:
        raise ValueError("Formato inválido.")
    salt = conteudo[4:20]
    nonce = conteudo[20:36]
    tag = conteudo[36:68]
    ciphertext = conteudo[68:]
    chave_enc, chave_mac = gerar_chaves(senha, salt)
    tag_calc = hmac.new(chave_mac, salt + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, tag_calc):
        raise ValueError("Senha incorreta ou arquivo alterado.")
    return xor_stream(ciphertext, chave_enc, nonce).decode("utf-8")

def mostrar_aviso(titulo: str, mensagem: str):
    conteudo = BoxLayout(orientation="vertical", padding=12, spacing=10)
    conteudo.add_widget(Label(text=mensagem))
    btn = Button(text="OK", size_hint_y=None, height=44)
    popup = Popup(title=titulo, content=conteudo, size_hint=(0.8, 0.35))
    btn.bind(on_press=popup.dismiss)
    conteudo.add_widget(btn)
    popup.open()

class CripLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=10, spacing=8, **kwargs)

        self.caminho_input = TextInput(
            hint_text="/storage/emulated/0/Download/nota.crip",
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        self.senha_input = TextInput(
            hint_text="Senha",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=44,
        )
        self.texto_input = TextInput(
            hint_text="Digite ou abra um texto .crip...",
            multiline=True,
        )

        botoes = BoxLayout(size_hint_y=None, height=48, spacing=8)
        btn_salvar = Button(text="Salvar .crip")
        btn_abrir = Button(text="Abrir .crip")
        btn_salvar.bind(on_press=self.salvar)
        btn_abrir.bind(on_press=self.abrir)
        botoes.add_widget(btn_salvar)
        botoes.add_widget(btn_abrir)

        self.add_widget(botoes)
        self.add_widget(self.caminho_input)
        self.add_widget(self.senha_input)
        self.add_widget(self.texto_input)

    def salvar(self, _):
        texto = self.texto_input.text.strip()
        senha = self.senha_input.text
        caminho = self.caminho_input.text.strip()
        if not texto or not senha or not caminho:
            mostrar_aviso("Aviso", "Preencha texto, senha e caminho do arquivo.")
            return
        if not caminho.lower().endswith(".crip"):
            caminho += ".crip"
        try:
            os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
            dados = criptografar_texto(texto, senha)
            with open(caminho, "wb") as f:
                f.write(dados)
            mostrar_aviso("Sucesso", f"Salvo em:\n{caminho}")
        except Exception as e:
            mostrar_aviso("Erro", f"Falha ao salvar: {e}")

    def abrir(self, _):
        senha = self.senha_input.text
        caminho = self.caminho_input.text.strip()
        if not caminho or not senha or not os.path.exists(caminho):
            mostrar_aviso("Aviso", "Informe um arquivo .crip existente e a senha.")
            return
        try:
            with open(caminho, "rb") as f:
                conteudo = f.read()
            self.texto_input.text = descriptografar_bytes(conteudo, senha)
            mostrar_aviso("Sucesso", "Arquivo descriptografado.")
        except Exception:
            mostrar_aviso("Erro", "Senha incorreta ou arquivo corrompido.")

class CripApp(App):
    def build(self):
        self.title = "Leitor e Criador .CRIP"
        return CripLayout()

if __name__ == "__main__":
    CripApp().run()