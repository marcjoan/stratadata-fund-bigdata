import pandas as pd
import pytest
from dashboard.generar import aggregate, EDA, FIELDS, render

def test_totals():
    assert [sum(r[k] for r in EDA) for k in ("n","bad","hist","dig")] == [162977,13236,46046,9145]

def test_parquet(tmp_path):
    path = tmp_path / "part.parquet"
    pd.DataFrame([["a"," P ",1,0,1],["b","P",0,1,None],["c",None,None,0,3]],columns=FIELDS).to_parquet(path)
    rows = aggregate(pd.read_parquet(path,columns=FIELDS))
    assert rows == [dict(p="P",n=2,bad=1,valid=2,hist=1,dig=1,known=1),
                    dict(p="Sin informar",n=1,bad=0,valid=0,hist=0,dig=0,known=0)]
    assert "@@DATA@@" not in render(rows,"test",[])

@pytest.mark.parametrize("id2,hist",[(" a ",1),("",0),(None,0),("b",2)])
def test_invalid(id2,hist):
    with pytest.raises(ValueError):
        aggregate(pd.DataFrame([["a","P",1,1,1],[id2,"P",1,hist,1]],columns=FIELDS))

from dashboard.generar import EXTRA, build, HISTORY, history, segments

def example():
    return pd.DataFrame([
        ['private_a','PRODUCT 1',1,1,1,30,1500,3000,350,.25,400,200,7],
        ['private_b','PRODUCT 2',0,0,0,60,3000,15000]+[None]*5,
        ['private_c','PRODUCT 1',0,1,0,23,800,2300,500,None,250,450,5]
    ],columns=FIELDS+EXTRA).assign(**{key:0 for key in HISTORY})

def test_bands():
    rows,items=build(example())
    assert items[2]['age'][1]['n']==1
    assert items[2]['amount'][1]['bad']==1
    assert items[2]['amount'][-1]['n']==1
    assert items[2]['income'][2]['n']==1

def test_missing_history():
    _,p=build(example())
    assert p[1]['stats'][4]==[None,0]
    assert p[2]['stats'][4]==[.25,1]
    assert p[2]['use'][-1]==dict(label='Sin dato',n=1)
    assert sum(i['n'] for i in p[2]['use'])==2

def test_export(tmp_path):
    path=tmp_path/'analytical.parquet'
    example().to_parquet(path)
    rows,profiles=build(pd.read_parquet(path))
    page=render(rows,'test',profiles)
    assert 'private_' not in page and '@@' not in page
    assert page.count('<section')==6

def test_history_checks():
    frame=example()
    frame['NUM_PREVIOUS_LOAN_APP']=[3,2,None]
    frame['NUM_STATUS_AUTHORIZED']=[3,1,None]
    frame['NUMBER_OF_PRODUCTS']=[0,2.5,None]
    h=history(frame)
    assert h['states']==[3,0,0,0]
    assert (h['base'],h['missing'],h['mismatch'])==(1,1,1)
    assert h['products']==[1,0,0,0]
    assert h['invalidProducts']==h['missingProducts']==1

def test_filter_boundaries():
    frame=example()
    frame['AGE_IN_YEARS']=[35,49,50]
    frame['HOME_OWNER']=[1,1,0]
    views=segments(frame)
    assert views['2-1'][1][2]['n']==2
    assert views['0-0'][1][2]['n']==3
    assert '3-2' not in views

def test_non_integer_counts():
    frame=example()
    frame['NUM_PREVIOUS_LOAN_APP']=[1.5,1,0]
    frame['NUM_STATUS_DENIED']=[1.5,1,0]
    assert history(frame)['states']==[0,1,0,0]

import json
from dashboard.conectar_ml import conectar
from dashboard.generar import monthly, MONTH_FIELDS, read_ml

def sample_month():
    df=pd.concat([example().iloc[[0]]]*10,ignore_index=True)
    df['CLIENT_ID']=[str(i) for i in range(10)]
    df['BEH_NUM_RECORDS']=[3]+[1]*9
    rec=[[str(i),str(i),'2021-01-01',100,20,30] for i in range(10)]
    rec.extend([['0','extra','2021-01-01',40,10,20],['0','extra','2021-03-01',10,3,7]])
    return df,pd.DataFrame(rec,columns=MONTH_FIELDS)

def test_client_month():
    series=monthly(*sample_month())
    assert series['dates']==['2021-01','2021-02','2021-03']
    assert series['values']['0-0'][2]==[[10,104,21,32],[0,None,None,None],[1,None,None,None]]

def test_no_duplicates():
    df,r=sample_month()
    with pytest.raises(ValueError,match='granularidad'):
        monthly(df,pd.concat([r,r.iloc[:1]]))

def test_notebook_once(tmp_path):
    p=tmp_path/'02.ipynb'
    cell={'cell_type':'code','source':['ConfusionMatrixDisplay.from_predictions()']}
    p.write_text(json.dumps({'cells':[cell]}))
    assert conectar(p) and not conectar(p)
    cells=json.loads(p.read_text(encoding="utf-8"))['cells']
    assert cells[0]==cell and len(cells)==2

def test_changed_totals():
    with pytest.raises(ValueError,match='muestra ML'):
        read_ml(example())
