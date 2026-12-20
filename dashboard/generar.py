"""Exportación local. Solo se incrustan recuentos agregados."""
from pathlib import Path
import json
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data/processed/analytical_dataset"
FIELDS = ["CLIENT_ID","NAME_PRODUCT_TYPE","NON_COMPLIANT_CONTRACT","HAS_BEHAVIOUR","DIGITAL_CLIENT"]

# Tabla por producto guardada en 03_eda_kpis.ipynb, dev ce1c3e3
EDA = [
    dict(p="PRODUCT 1", n=147470, bad=12375, valid=147470, hist=45310, dig=8424, known=147470),
    dict(p="PRODUCT 2", n=15507, bad=861, valid=15507, hist=736, dig=721, known=15507),
]

def aggregate(df):
    ids = df.CLIENT_ID.astype("string").str.strip()
    if df.empty or ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError("Se necesita una fila por CLIENT_ID válido y una cartera no vacía.")
    if not df.HAS_BEHAVIOUR.isin([0,1]).all():
        raise ValueError("HAS_BEHAVIOUR debe ser 0 o 1.")
    product = df.NAME_PRODUCT_TYPE.astype("string").str.strip().fillna("").replace("", "Sin informar")
    if product.nunique() > 100:
        raise ValueError("Revisar la granularidad de NAME_PRODUCT_TYPE antes de exportar.")
    target, digital = df.NON_COMPLIANT_CONTRACT, df.DIGITAL_CLIENT
    frame = pd.DataFrame(dict(p=product,n=1,bad=target.eq(1).fillna(False),
        valid=target.isin([0,1]),hist=df.HAS_BEHAVIOUR.astype(int),
        dig=digital.eq(1).fillna(False),known=digital.isin([0,1])))
    return frame.groupby("p",as_index=False).sum().to_dict("records")

EXTRA = ["AGE_IN_YEARS", "TOTAL_INCOME", "AMOUNT_PRODUCT", "BEH_AVG_BALANCE",
         "BEH_AVG_UTILIZATION", "BEH_TOTAL_PAYMENT", "BEH_TOTAL_DRAWINGS", "BEH_NUM_RECORDS"]
BINS = {
    "AGE_IN_YEARS": ([25,35,50,60], ["< 25","25–34","35–49","50–59","60 o más"]),
    "TOTAL_INCOME": ([1000,1500,2000,3000], ["< 1.000","1.000 – <1.500","1.500 – <2.000","2.000 – <3.000","≥ 3.000"]),
    "AMOUNT_PRODUCT": ([3000,6000,10000,15000], ["< 3.000","3.000 – <6.000","6.000 – <10.000","10.000 – <15.000","≥ 15.000"]),
    "BEH_AVG_UTILIZATION": ([.25,.5,.75,1], ["< 25 %","25 – <50 %","50 – <75 %","75 – <100 %","≥ 100 %"]),
}

def distribution(frame, field):
    cuts, labels = BINS[field]
    band = pd.cut(frame[field], [-float("inf"), *cuts, float("inf")], labels=labels, right=False)
    out = []
    for label in labels + ["Sin dato"]:
        subset = frame.loc[band.isna() if label=="Sin dato" else band.eq(label)]
        if label=="Sin dato" and subset.empty:
            continue
        target = subset.NON_COMPLIANT_CONTRACT
        if field != "AMOUNT_PRODUCT":
            out.append(dict(label=label,n=len(subset)))
            continue
        out.append(dict(label=label,n=len(subset),bad=int(target.eq(1).sum()),
                        valid=int(target.isin([0,1]).sum())))
    return out

STATUS = ["NUM_STATUS_AUTHORIZED","NUM_STATUS_DENIED","NUM_STATUS_ANNULLED","NUM_STATUS_NOT_USED"]
HISTORY = ["HOME_OWNER","NUMBER_OF_PRODUCTS","NUM_PREVIOUS_LOAN_APP",*STATUS]

def history(frame):
    counts = frame[["NUM_PREVIOUS_LOAN_APP",*STATUS]]
    complete = counts.notna().all(axis=1)
    valid = (complete & counts.ge(0).all(axis=1) & counts.mod(1).eq(0).all(axis=1)
             & counts[STATUS].sum(axis=1).eq(counts.NUM_PREVIOUS_LOAN_APP))
    products = frame.NUMBER_OF_PRODUCTS
    clean = products[products.ge(0) & products.mod(1).eq(0)]
    return dict(base=int(valid.sum()),missing=int((~complete).sum()),
                mismatch=int((complete & ~valid).sum()),
                states=[int(x) for x in counts.loc[valid,STATUS].sum()],
                products=[int(clean.eq(i).sum()) for i in range(3)]+[int(clean.ge(3).sum())],
                missingProducts=int(products.isna().sum()),
                invalidProducts=int(products.notna().sum()-len(clean)))

def segments(df):
    age,owner=df.AGE_IN_YEARS,df.HOME_OWNER
    out={}
    for i,ages in enumerate([age.index==age.index,age.lt(35),age.ge(35)&age.lt(50),age.ge(50)]):
        for j,homes in enumerate([owner.index==owner.index,owner.eq(1),owner.eq(0)]):
            part=df.loc[ages & homes]
            if part.NAME_PRODUCT_TYPE.nunique()!=2:
                continue
            rows,profiles=build(part)
            out[f"{i}-{j}"]=[rows,profiles]
    return out

def summary(frame):
    h = frame.loc[frame.HAS_BEHAVIOUR.eq(1)]
    def stats(x):
        values = x.dropna()
        return [round(float(values.median()),5) if len(values) else None,len(values)]
    return dict(n=len(frame),h=len(h),loans=history(frame),
                stats=[stats((h if field.startswith("BEH_") else frame)[field]) for field in EXTRA],
                age=distribution(frame,EXTRA[0]),income=distribution(frame,EXTRA[1]),
                amount=distribution(frame,EXTRA[2]),use=distribution(h,EXTRA[4]))

MONTH_VALUES=["CREDIT_CARD_BALANCE","CREDIT_CARD_PAYMENT","CREDIT_CARD_DRAWINGS"]
MONTH_FIELDS=["CLIENT_ID","CONTRACT_ID","DATE",*MONTH_VALUES]

def monthly(frame, records):
    """Suma de contratos por cliente y mes, después media entre clientes observados."""
    if records.empty or records[MONTH_FIELDS].isna().any().any():
        raise ValueError("Revisar el histórico: faltan importes, claves o fechas.")
    dates=pd.to_datetime(records.DATE)
    month=dates.dt.to_period("M")
    if dates.groupby(month).nunique().gt(1).any() or records.duplicated(["CONTRACT_ID","DATE"]).any():
        raise ValueError("Revisar la granularidad mensual antes de sumar saldos.")
    lookup=frame.set_index("CLIENT_ID")
    if set(records.CLIENT_ID)!=set(lookup.index[lookup.HAS_BEHAVIOUR.eq(1)]):
        raise ValueError("Las coberturas de los dos Parquet no coinciden. Regenera el ETL.")
    lookup=lookup.loc[lookup.HAS_BEHAVIOUR.eq(1)]
    if not records.CLIENT_ID.value_counts().reindex(lookup.index).eq(lookup.BEH_NUM_RECORDS).all():
        raise ValueError("Recuentos de registros incompatibles con el ETL.")
    cal=pd.period_range(month.min(),month.max(),freq="M")
    number=month.astype("int64")-cal[0].ordinal
    ids=lookup.index.get_indexer(records.CLIENT_ID)
    x=records.groupby([ids,number],sort=False)[MONTH_VALUES].sum()
    x.index.names=["id","m"]
    x=x.reset_index()
    def assign(series):
        return series.to_numpy()[x.id.to_numpy()]
    x["a"]=assign(pd.cut(lookup.AGE_IN_YEARS,[-float("inf"),35,50,float("inf")],right=False,labels=False).fillna(3).astype(int)+1)
    x["o"]=assign(lookup.HOME_OWNER.map({1:1,0:2}).fillna(3).astype(int))
    x["p"]=assign(lookup.NAME_PRODUCT_TYPE.str.strip().map({"PRODUCT 1":0,"PRODUCT 2":1}))
    x["n"]=1
    cols=["n",*MONTH_VALUES]
    tiny=x.groupby(["a","o","p","m"],as_index=False)[cols].sum()
    result={}
    for i in range(4):
        for j in range(3):
            piece=tiny
            if i: piece=piece[piece.a==i]
            if j: piece=piece[piece.o==j]
            result[f"{i}-{j}"]=[]
            for k in range(3):
                part=piece if k==2 else piece[piece.p==k]
                tab=part.groupby("m")[cols].sum().reindex(range(len(cal)),fill_value=0)
                result[f"{i}-{j}"].append([[int(n),*[round(v/n,2) if n>=10 else None for v in amounts]]
                                           for n,*amounts in tab.itertuples(index=False,name=None)])
    return {"dates":cal.astype(str).tolist(),"values":result}

def read_ml(frame):
    report=json.loads((HERE/"metricas_ml.json").read_text(encoding="utf-8"))
    if report["n"]!=len(frame) or report["positivos"]!=int(frame.NON_COMPLIANT_CONTRACT.eq(1).sum()):
        raise ValueError("La muestra ML ha cambiado. Reejecuta 02_machine_learning.ipynb antes de generar.")
    for name in (report["referencia"],report["seleccionado"]):
        m=report["prueba"][name]
        if sum(m[k] for k in ("tn","fp","fn","tp"))!=report["n_test"]:
            raise ValueError("La matriz de confusión no coincide con la muestra.")
        if not all(0<=v<=1 for v in [m["precision"],m["recall"],m["ap"],m["f1"],m["umbral"],*report["validacion"].values()]):
            raise ValueError("Métricas fuera de rango.")
    return report

def render(rows, source, profiles, subsets=None, series=None, ml=None):
    template = (HERE / "plantilla.html").read_text(encoding="utf-8")
    def encode(data):
        return json.dumps(data,ensure_ascii=True,allow_nan=False).replace("<",r"\u003c")
    return template.replace("@@SOURCE@@",source).replace("@@DATA@@",encode(rows)).replace("@@PROFILES@@",encode(profiles)).replace("@@SEGMENTS@@",encode(subsets or {})).replace("@@MONTHS@@",encode(series)).replace("@@ML@@",encode(ml))

def build(frame):
    rows = aggregate(frame)
    if [r["p"] for r in rows] != ["PRODUCT 1","PRODUCT 2"]:
        raise ValueError("Revisar las categorías de producto antes de exportar este diseño de dos productos.")
    product = frame.NAME_PRODUCT_TYPE.str.strip()
    profiles = [summary(frame.loc[product.eq(row["p"])]) for row in rows] + [summary(frame)]
    for block in profiles:
        for name in ("age","income","amount","use"):
            expected = block["h"] if name=="use" else block["n"]
            if sum(item["n"] for item in block[name]) != expected:
                raise ValueError("Distribución incompleta en "+name)
    return rows,profiles

if __name__ == "__main__":
    df=pd.read_parquet(DATA,columns=FIELDS+EXTRA+HISTORY)
    views=segments(df)
    rows,profiles=views.pop("0-0")
    print("Comparación con EDA por producto:", "coincide" if rows==EDA else "DIFERENCIAS. Revisar antes de entregar.")
    report=read_ml(df)
    series=monthly(df,pd.read_parquet(DATA.parent/"behavioural_clean",columns=MONTH_FIELDS))
    path = HERE / "FinPlus.html"
    path.write_text(render(rows,"ETL · analytical_dataset",profiles,views,series,report),encoding="utf-8")
    print(path)
