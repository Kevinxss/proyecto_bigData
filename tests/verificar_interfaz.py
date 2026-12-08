"""Prueba de interfaz real mediante Streamlit AppTest; ejecutar desde la raíz."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

app = Path(__file__).resolve().parents[1] / 'dashboard' / 'app.py'
at = AppTest.from_file(str(app), default_timeout=60).run()
assert not at.exception, [e.message for e in at.exception]
assert not at.error, [e.value for e in at.error]
assert len(at.radio) == 1
assert any(m.label == 'Probabilidad condicional' and m.value == '70.48%' for m in at.metric)
at.radio[0].set_value('1+ tipos').run()
assert not at.exception
assert any(m.label == 'Probabilidad condicional' and m.value == '34.80%' for m in at.metric)
at.selectbox[0].set_value('cargador').run()
assert not at.exception
print('INTERFAZ VALIDADA: vistas, cambio de población y filtro de reglas')
