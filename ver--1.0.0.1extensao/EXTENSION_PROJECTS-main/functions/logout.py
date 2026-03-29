from flask import Flask, session, redirect, url_for
import os
app = Flask(__name__)
app.secret_key = os.urandom(24)

def logout():
    session.pop('usuario', None) # limpa toda a sessão
    return redirect(url_for('home2'))  # redireciona pro login