import numpy as np
import pandas as pd
import pytest

from modules import m01_quality_calibration as cal
from modules.m01_v2_experiment import synth_ids
from modules.m01_v2_evaluation import binary


def example():
    rng = np.random.default_rng(456)
    df = pd.DataFrame({k:rng.random(100) for k in cal.FIELDS})
    df["image_id"] = [f"x{i:03}" for i in range(len(df))]
    df["calibration"] = True
    df["mask_status"] = "provisional"
    df["kind"] = np.where(df.index%2,"gaussian_blur","cast")
    return df


def test_fit_and_score_repeatable():
    a=example()
    p,metrics=cal.fit(a,a,{"blur":.05})
    assert set(metrics.method)==set(cal.CANDIDATES)
    assert p["method"]==metrics.loc[metrics.balanced.idxmax(),"method"]
    assert sum(p["weights"].values())==pytest.approx(1)
    scores=cal.score(a,p)
    assert np.all((scores>=0)&(scores<=100))
    assert np.isfinite(scores).all().all()
    b=a.assign(variance=999.,label="xxx")
    pd.testing.assert_frame_equal(scores,cal.score(b,p))
    pd.testing.assert_frame_equal(cal.blur_evidence(a,p),cal.blur_evidence(b,p))


def test_keep_separate():
    df=example()
    df.loc[50:,"calibration"]=False
    assert not set(synth_ids(df,True)) & set(synth_ids(df,False))
    assert synth_ids(df,True)==synth_ids(df.iloc[::-1],True)
    with pytest.raises(ValueError):
        cal.fit(df.iloc[:50],df.iloc[50:],{"blur":.1})
    with pytest.raises(ValueError):
        cal.fit(df,df,{"blur":.1})
    with pytest.raises(ValueError):
        cal.fit(df.iloc[:10],df.iloc[11:20],{"blur":.1})


def test_ranks_and_ties():
    y=np.array([1,0,1,0])
    m=binary(y,y,y)
    assert m["roc_auc"]==m["pr_auc"]==m["macro_f1"]==1
    ties=binary(y,np.zeros_like(y),np.zeros_like(y))
    assert ties["precision"] is None
    assert ties["roc_auc"]==ties["pr_auc"]==.5
    with pytest.raises(ValueError):
        binary(y,y,[1,np.nan,0,1])


def test_robust_constant():
    a=pd.DataFrame({"x":[2.,2.,2.]})
    s=cal.robust(a.x)
    assert s["median"]==2 and s["mad"]==0
    assert cal.z(a,"x",{"stats":{"x":s}}).isna().all()
    with pytest.raises(ValueError):
        cal.robust(pd.Series([np.inf,3]))
