"""Measure a rendered file without loading the entire recording into memory."""
import argparse
import json
import numpy as np
import soundfile as sf
from scipy.signal import correlate

def analyze(path):
    peak = power = jumps = 0.
    count = clipped = 0
    prev = None
    windows = []
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        duration = len(f)/sr
        for block in f.blocks(blocksize=sr, dtype="float32", always_2d=True):
            peak = max(peak,float(np.max(np.abs(block))))
            clipped += int(np.sum(np.abs(block) >= 32767/32768))
            power += float(np.sum(block.astype("float64")**2))
            count += block.size
            if prev is not None:
                jumps = max(jumps,float(np.max(np.abs(block[0]-prev))))
            jumps = max(jumps,float(np.max(np.abs(np.diff(block,axis=0)))))
            prev = block[-1].copy()
            # Short fingerprints at one-second intervals.
            windows.append(block[:min(2048,len(block))].mean(axis=1))
    fingerprints = np.array([np.pad(w,(0,2048-len(w))) for w in windows])
    fingerprints /= np.maximum(np.linalg.norm(fingerprints,axis=1,keepdims=True),1e-12)
    sim = fingerprints @ fingerprints.T
    np.fill_diagonal(sim,0)
    return dict(sample_rate=sr,seconds=duration,peak=peak,rms=(power/count)**.5,
                full_scale_samples=clipped,max_adjacent_sample_delta=jumps,
                max_distinct_fingerprint_correlation=float(np.max(sim)),
                fingerprint_pairs_above_095=int(np.sum(np.triu(sim>.95,1))))

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file")
    print(json.dumps(analyze(p.parse_args().file),indent=2))
