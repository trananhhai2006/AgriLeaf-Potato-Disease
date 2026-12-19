"""Kiểm thử vận hành độc lập với tập ảnh cục bộ."""
import json
import cv2
import numpy as np
import pandas as pd
import pytest
from scipy.ndimage import median_filter

from modules import m01_quality as v1
from experiments.m01 import reference as v2
from experiments.m01 import variants as d
from experiments.m01 import calibration as c
from modules.m01_core import illumination as light
from modules.m01_core import noise as noise
from modules.m01_core.features import Frame
from modules.m01_quality import assess_quality, MODES
from modules.m01_core.config import portable
from modules.m01_core.quality_policy import recommend
from modules.m02_point_piecewise import gamma_correct


@pytest.fixture
def rgb():
    return np.random.default_rng(100).integers(40,181,(64,64,3),dtype=np.uint8)


@pytest.mark.parametrize("s",[3,5,7])
def test_median_mad(rgb,s):
    y = rgb[:,:,0].copy()
    m,mad = noise.local_stats(y,s)
    assert np.array_equal(m,median_filter(y,size=s,mode="nearest"))
    assert np.array_equal(m,cv2.medianBlur(y,s))
    w = y[10-s//2:11+s//2,10-s//2:11+s//2]
    assert mad[10,10]==np.median(abs(w.astype(float)-np.median(w)))
    small = np.array([[1,2,3],[4,255,6],[7,8,9]],np.uint8)
    a,b = noise.local_stats(small,3)
    assert a[1,1]==6 and b[1,1]==3


def test_robust_impulse_cluster():
    y = np.full((64,64),115,np.uint8)
    y[4,4] = 255
    y[21,11:13] = 0
    s = noise.impulse(y,None)
    assert s["isolated"]==1/y.size and s["cluster"]==2/y.size
    assert s["local_mad"]==3/y.size
    y[32:] = 255
    assert noise.impulse(y,None)["local_mad"]==3/y.size


def test_transform_basis(rgb):
    y = rgb[:8,:8,0].astype(float)
    b = noise.basis()
    assert np.allclose(b@b.T,np.eye(len(b)),atol=2e-6)
    i,j = np.indices((8,8))
    assert np.allclose(b@y.ravel(),cv2.dct(y)[i+j>=11],atol=2e-5)


def test_noise_increment():
    x = np.full((128,128,3),124,np.uint8)
    for level in (1,2,3):
        z = d.variant(x,"fixture","gaussian_noise",level)
        assert abs(noise.band(z[:,:,0])["dct_noise"]-d.LEVELS["gaussian_noise"][level-1])<1.5


def test_field_no_black_and_mask_edge():
    x = np.zeros((64,64),np.float32)
    x[10:45,5:40] = .6
    m = x>0
    a = light.field(x,m,8)
    assert np.allclose(a[np.isfinite(a)],.6,atol=2e-6)
    assert np.isnan(light.field(x,m&False,10)).all()
    with pytest.raises(ValueError):
        light.field(x,m,-1)
    x = np.tile(np.linspace(0,1,64,dtype=np.float32),(64,1))
    assert np.mean(np.diff(light.field(x,None,8),axis=1))>0


@pytest.mark.parametrize("level",[0,120,255])
@pytest.mark.parametrize("mode",MODES)
def test_degenerate(mode,level):
    img = np.full((32,32,3),level,np.uint8)
    a = assess_quality(img,mode=mode,config=portable())
    json.dumps(a,allow_nan=False)
    assert a["review_required"] and a["quality_metrics"]["rms"]==0
    assert a["quality_flags"]["clipping"]==(level!=120)
    assert a["quality_score"] is None


@pytest.mark.parametrize("value",[np.nan,np.inf,-1,256,"bad"])
def test_bad_input(value):
    with pytest.raises((TypeError,ValueError)):
        assess_quality(np.full((12,12,3),value),config=portable())


def test_mode_and_masks(rgb):
    with pytest.raises(ValueError):
        assess_quality(rgb,mode="other",config=portable())
    with pytest.raises(ValueError):
        assess_quality(rgb,np.ones((16,16),bool),config=portable())
    with pytest.raises(ValueError):
        assess_quality(rgb,rgb[:,:,0],config=portable())
    for m in (np.zeros((64,64),bool),np.ones((64,64),bool),np.eye(64,dtype=bool)):
        a = assess_quality(rgb,m,config=portable())
        assert a["quality_flags"]["mask"] and a["review_required"]
        assert a["quality_metrics"]["roi_span"] is None
        assert a["quality_metrics"]["mean"]==v1.measure(v1.rgb_to_gray(rgb))["mean"]


def test_untrusted_overrides_geometry(rgb):
    m = np.indices((64,64))[0]>20
    cfg = portable()
    q = assess_quality(rgb,m,config=cfg,image_id=cfg["audited_masks"][0])
    assert q["mask_status"]=="uncertain"
    assert any(s["target"]=="M2" for s in q["recommendations"])


def test_cache_lazy_and_compatibility(rgb):
    rgb.flags.writeable = False
    x = Frame(rgb)
    assert x.parts is x.parts and x.energy is x.energy
    x.add("band")
    g = x.d.copy()
    x.add("band")
    assert g==x.d and "colors" not in x.__dict__
    fast,default,research = [assess_quality(rgb,mode=k,config=portable()) for k in MODES]
    assert fast["quality_flags"]["jpeg"] is None
    assert fast["quality_metrics"]["maps"] is None and "field" not in default["activated"]
    assert len(research["quality_metrics"]["maps"])==6
    assert set(default["quality_flags"])==set(research["quality_flags"])
    for key in v1.METRICS:
        assert fast["quality_metrics"][key]==default["quality_metrics"][key]==research["quality_metrics"][key]
    assert np.array_equal(gamma_correct(v1.rgb_to_gray(rgb),1),v1.rgb_to_gray(rgb))
    for k in ("blur","impulse","color","jpeg","uneven"):
        assert default["quality_flags"][k]==research["quality_flags"][k]


def test_multiple_and_policy():
    r = recommend({"noise":True,"blur":True,"dark":True},[])
    assert r["review_required"]
    assert {x["target"] for x in r["recommendations"]}=={"M4","M2","Review"}
    assert all(not x["executed"] for x in r["recommendations"])
    assert "Gamma" in str(r)
    assert recommend({},[])["recommendations"][0]["target"]=="Keep"
    assert recommend({"severe_blur":True},[])["review_required"]
    with pytest.raises(ValueError):
        recommend({"dark":True,"bright":True},[])


@pytest.mark.parametrize("kind",["blur_noise","noise_blur","mixed","noise_dark","light_blur",
                                 "shadow","spot","multi","salt_pepper","noise_jpeg"])
def test_interventions_reproducible(rgb,kind):
    orig = rgb.copy()
    a = d.variant(rgb,"123",kind,2)
    b = d.variant(rgb,"123",kind,2)
    assert np.array_equal(a,b) and np.array_equal(orig,rgb)
    assert not np.shares_memory(rgb,a) and not np.array_equal(a,rgb)
    assert set(d.truth("mixed"))=={"blur","noise","dark"}


def test_different_order(rgb):
    assert not np.array_equal(d.variant(rgb,"id","noise_blur",2),d.variant(rgb,"id","blur_noise",2))


def test_calibration_leak_and_lock(tmp_path):
    df = pd.DataFrame(dict(image_id=["a","b"],kind=["mixed","mixed"],level=[1,1]))
    plan = dict(fit=["a"],hold=["x"],previous_fit=["b"],previous_hold=["y"])
    c.check_fit(df,plan)
    for other in (dict(hold=["a"]),dict(hold=["b"]),dict(fit=["x"])):
        with pytest.raises(ValueError):
            c.check_fit(df,{**plan,**other})
    (tmp_path/"parameters.json").write_text("{}")
    (tmp_path/"lock.json").write_text('{"sha256":"different"}')
    with pytest.raises(ValueError):
        c.read_locked(tmp_path)
    assert c.best_cut(np.array([0,1,1],bool),np.array([0.,1.,1.]))==.5


def test_output_boundaries():
    for folder in (v1.SOURCE,v1.OUTPUT,v2.OUT,v2.SECOND):
        with pytest.raises(ValueError):
            d.save(str(folder/"forbidden.json"),{})
    assert len({d.OUT,v1.OUTPUT,v2.OUT,v2.SECOND})==4


def test_no_auto_sharpen_noisy(rgb):
    a = assess_quality(d.variant(rgb,"noise","mixed",3),config=portable())
    if a["quality_flags"]["noise"]:
        assert "M6" not in [x["target"] for x in a["recommendations"]]
