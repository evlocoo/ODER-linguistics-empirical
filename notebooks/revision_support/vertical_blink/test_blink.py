import tempfile
from pathlib import Path
import numpy as np
from blink import fit_blink_transfer, correct_roi_segment, _eye_steps

fs=1024
names=["FP2","VEOG_lower","FCz","Cz","CPz","Pz"]
beta=np.array([.20,.16,.09,.05])
def fit(d,targets,**kw):
    return fit_blink_transfer(d,names,fs,targets,fp2="fp2",lower_eye="VEOG_lower",**kw)


def check_blink_correction(data):
    centers=np.arange(1,72,2)*fs
    eye=np.zeros(data.shape[1])
    width=round(.1*fs)
    for i,k in enumerate(centers):
        eye[k:k+width]=(150+i)*(-1)**i
    data[0]=4500+eye
    data[1]=4500
    for ch,b in enumerate(beta,2):
        data[ch]=900*ch+b*eye
    # Deliberately distort the excluded target, known bad epoch, and cross-break events.
    for k in [centers[0],centers[3]]:
        data[2:,k:k+width]+=1000*eye[k:k+width]
    mask=[(centers[3]-width,centers[3]+2*width)]
    r=fit(data,[centers[0]],breaks=[centers[5]+width//2],invalid_intervals=mask)
    assert r["status"]=="ok" and r["n_events"]==len(centers)-3, r
    assert not any(abs(x-centers[0])<2*width or abs(x-centers[3])<2*width for x in r["event_samples"])
    np.testing.assert_allclose(r["beta"],beta,atol=1e-6)
    assert max(r["held_out"]["corrected_median_abs_ratio"]) < 1e-6
    assert all(r["held_out"]["lower_after_correction"])
    s=centers[4]-width
    stop=centers[4]+2*width
    seg=correct_roi_segment(data,names,s,stop,fp2="fp2",lower_eye="veog_lower",beta=r["beta"])
    np.testing.assert_allclose(seg,np.tile(np.arange(2,6)[:,None]*900,(1,stop-s)),atol=.0002)
    sparse=fit(data[:,:4*fs],[centers[0]])
    assert sparse["beta"] is None and sparse["n_events"]<10
    data[2,centers[7]] = np.nan
    assert fit(data,[centers[0]],breaks=[centers[5]+width//2],invalid_intervals=mask)["n_events"]==r["n_events"]-1
    try:
        fit_blink_transfer(data,names,fs,[centers[0]],fp2="FP2",lower_eye="EXG3")
    except ValueError: pass
    else: raise AssertionError("Ambiguous/absent electrodes must fail")
    # Confirm centered-step indexing and treatment of mixed finite and nonfinite inputs.
    v=np.array([0,0,2,2,np.nan,1,2,2],float)
    es=_eye_steps(v,2)
    assert es[2]==2 and np.isnan(es[3:7]).all()


with tempfile.TemporaryDirectory() as td:
    data=np.memmap(Path(td)/"test.fdt",dtype="<f4",mode="w+",shape=(6,75*fs),order="F")
    try:
        check_blink_correction(data)
    finally:
        # NumPy memmap has no public close method. Release the file mapping before
        # TemporaryDirectory tries to unlink test.fdt on Windows.
        data._mmap.close()

print("PASS: native F-order float32 memmap, slope recovery, held-out events, event/segment exclusions, missing amplitudes, label guards, sparse calibration and raw-scale correction.")
