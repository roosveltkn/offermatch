import python_refresh
from python_refresh.texte import slugifier


def test_slugifier():
    assert slugifier("Développeur Full Stack !") == "developpeur-full-stack"

def test_slugifier_espaces_et_tirets():
    assert slugifier("  AI -- Engineer  ") == "ai-engineer"

def test_version_lue_depuis_pyproject():
    assert python_refresh.__version__ == "0.1.0"