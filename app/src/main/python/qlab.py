"""Utilidades para compartir datos entre Python y R dentro de Quarto Lab.

Ambos motores trabajan en la misma carpeta «datos». Python escribe CSV y R lo lee
con qlab_get("nombre"); R escribe con qlab_share(df, "nombre") y Python lo lee aquí."""
import os


def share(df, name):
    """Guarda un DataFrame de pandas como <name>.csv para usarlo desde R."""
    df.to_csv(os.path.join(os.getcwd(), f"{name}.csv"), index=False)
    return name


def get(name):
    """Lee <name>.csv (por ejemplo, generado en R con qlab_share)."""
    import pandas as pd
    return pd.read_csv(os.path.join(os.getcwd(), f"{name}.csv"))


def files():
    """Lista los archivos de la carpeta compartida."""
    return sorted(os.listdir(os.getcwd()))
