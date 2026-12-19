"""Añade una celda al notebook del equipo si aún no existe. No sustituye sus experimentos."""
import json
from pathlib import Path
from uuid import uuid4

CELL = """# Exportación para el dashboard FinPlus
import json
from sklearn.metrics import confusion_matrix
import sklearn

evaluacion = {}
for fila in resultados:
    nombre = fila["Modelo"]
    score = modelos[nombre].predict_proba(X_prueba)[:, 1]
    pred = score >= fila["Umbral"]
    tn, fp, fn, tp = confusion_matrix(y_prueba, pred, labels=[0, 1]).ravel()
    evaluacion[nombre] = {
        "ap": float(fila["AP"]), "umbral": float(fila["Umbral"]),
        "precision": float(fila["Precisión"]), "recall": float(fila["Recall"]),
        "f1": float(fila["F1"]), "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)
    }
informe = {
    "sklearn": sklearn.__version__, "n": len(y), "positivos": int(y.sum()),
    "referencia": referencia, "seleccionado": seleccionado,
    "n_val": len(y_validacion), "n_test": len(y_prueba),
    "validacion": {k:float(v) for k,v in ap_validacion.items()}, "prueba": evaluacion
}
destino = raiz / "dashboard" / "metricas_ml.json"
destino.parent.mkdir(exist_ok=True)
temporal = destino.with_suffix(".tmp")
temporal.write_text(json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
temporal.replace(destino)
print("Métricas agregadas guardadas en dashboard/metricas_ml.json")
"""

def conectar(path):
    doc=json.loads(path.read_text(encoding="utf-8"))
    if any("finplus-export" in cell.get("metadata",{}).get("tags",[]) for cell in doc["cells"]):
        return False
    if not any("ConfusionMatrixDisplay.from_predictions" in "".join(c["source"]) for c in doc["cells"]):
        raise ValueError("Revisar el notebook. No se encontró la evaluación de prueba esperada.")
    cell=dict(cell_type="code",execution_count=None,outputs=[],metadata={"tags":["finplus-export"]},source=CELL.splitlines(True))
    if doc.get("nbformat_minor",0)>=5:
        cell["id"]=uuid4().hex[:8]
    doc["cells"].append(cell)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc,ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    tmp.replace(path)
    return True

if __name__=="__main__":
    path=Path(__file__).resolve().parents[1]/"notebooks"/"02_machine_learning.ipynb"
    print("Celda añadida. Ejecuta el notebook completo." if conectar(path) else "La celda ya existe.")
