"""Conditional order structure after removing the known Bifid marker prefixes."""
from __future__ import annotations
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import chi2_contingency

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT / "experiments/070-binary-partitions-2026-10-13"))
from probe import inputs, O

TRIALS = 100_000
SEED = 20261014


def table(values: np.ndarray, groups: np.ndarray, classes: int) -> np.ndarray:
    return np.bincount(groups*classes + values, minlength=(int(groups.max())+1)*classes).reshape(-1,classes)


def prepare(values: np.ndarray, groups: np.ndarray, classes: int) -> tuple[np.ndarray,np.ndarray,np.ndarray]:
    # Remove absent groups/symbols before testing; row sizes need not be equal.
    tab = table(values,groups,classes)
    rows, cols = tab.sum(1)>0, tab.sum(0)>0
    compact = tab[rows][:,cols]
    expected = compact.sum(1)[:,None] * compact.sum(0)[None,:] / compact.sum()
    return expected,rows,cols


def score(values: np.ndarray, groups: np.ndarray, classes: int,
          prepared: tuple[np.ndarray,np.ndarray,np.ndarray]) -> float:
    expected,rows,cols = prepared
    actual = table(values,groups,classes)[rows][:,cols]
    return float(((actual-expected)**2/expected).sum())


def validate() -> dict:
    values = np.array([0]*12 + [1]*4 + [0]*4 + [1]*12)
    groups = np.array([0]*16+[1]*16)
    prep=prepare(values,groups,2)
    statistic=score(values,groups,2,prep)
    assert statistic == 8.0
    assert statistic == chi2_contingency(table(values,groups,2),correction=False)[0]
    # A stronger planted ordering goes through the same production path.
    plant = np.array([0]*16+[1]*16)
    prep=prepare(plant,groups,2)
    observed=score(plant,groups,2,prep)
    assert observed == 32.0
    rng=np.random.default_rng(SEED)
    exceed=sum(score(rng.permutation(plant),groups,2,prep)>=observed for _ in range(1000))
    assert exceed == 0
    return dict(known_2x2_statistic=statistic,scipy_agreement="PASS",planted_shuffle_exceedances=exceed,
                planted_shuffle_trials=1000)


def main() -> None:
    controls=validate()
    x=inputs()
    payload,selector=x["payload"],x["selector"]
    alphabet="".join(sorted(set(payload)))
    vals=np.array([alphabet.index(c) for c in payload])
    original_indices=np.arange(256)
    selectors=np.array(["BCDE".index(c) for c in selector])
    source_pairs=np.array(x["keep"])
    masks={"full256":np.ones(256,dtype=bool),"after_SHA_header":source_pairs>=10,
           "after_Z":source_pairs>=49}
    assert [int(mask.sum()) for mask in masks.values()] == [256,247,211]
    records=[]
    for object_index,(name,mask) in enumerate(masks.items()):
        v=vals[mask]
        states=selectors[mask]
        rows=original_indices[mask]//16
        halves=(original_indices[mask]>=128).astype(int)
        groups={"original_rows":rows,"original_halves":halves}
        prepared={label:prepare(v,g,len(alphabet)) for label,g in groups.items()}
        observed={label:score(v,g,len(alphabet),prepared[label]) for label,g in groups.items()}
        for label,g in groups.items():
            actual=table(v,g,len(alphabet)); actual=actual[actual.sum(1)>0][:,actual.sum(0)>0]
            ref=chi2_contingency(actual,correction=False)[0]
            assert np.isclose(observed[label],ref)
        counts=Counter(payload[i] for i in np.flatnonzero(mask))
        contingency=table(v,states,len(alphabet))
        class_positions=[np.flatnonzero(states==c) for c in range(4)]
        for null_index,null in enumerate(("unrestricted","within_selector_classes")):
            rng=np.random.default_rng(SEED + object_index*10 + null_index)
            exceed={label:0 for label in groups}
            sums={label:0.0 for label in groups}
            squares={label:0.0 for label in groups}
            for trial in range(TRIALS):
                if null == "unrestricted":
                    shuffled=rng.permutation(v)
                else:
                    shuffled=v.copy()
                    for positions in class_positions:
                        shuffled[positions]=rng.permutation(v[positions])
                    if trial<10:
                        assert np.array_equal(table(shuffled,states,len(alphabet)),contingency)
                        # Legal source restrictions: a missing K at(1,4) means
                        # row1 cannot have source column4; within-class shuffles
                        # retain exactly these restrictions and the IO omissions.
                        for value,state in zip(shuffled,states):
                            ch=alphabet[value]; odd="BCDE"[state]
                            ar,br=divmod(x["square"].index(odd),5)
                            ac,bc=divmod(x["square"].index(ch),5)
                            assert x["square"][5*ar+ac] in "ABCDEFGHI"
                            assert x["square"][5*br+bc] in "ABCDEFGHI"
                for label,g in groups.items():
                    statistic=score(shuffled,g,len(alphabet),prepared[label])
                    exceed[label] += statistic >= observed[label]-1e-10
                    sums[label] += statistic
                    squares[label] += statistic*statistic
            output={}
            for label in groups:
                p=(exceed[label]+1)/(TRIALS+1)
                mean=sums[label]/TRIALS
                output[label]=dict(observed=observed[label],exceedances=exceed[label],p_mc=p,
                                   p_mc_standard_error=float(np.sqrt(p*(1-p)/(TRIALS+1))),
                                   null_mean=mean,null_sd=float(np.sqrt(max(0,squares[label]/TRIALS-mean*mean))))
            records.append(dict(object=name,null=null,size=len(v),row_sizes=np.bincount(rows).tolist(),
                                half_sizes=np.bincount(halves).tolist(),letter_counts=dict(counts),
                                observed_selector_letter_table=contingency.tolist(),statistics=output))
            print(json.dumps(dict(object=name,null=null,size=len(v),statistics=output)),flush=True)
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),primary_sha256=O.sha(x["page"]).hex(),
                protocol_sha256=O.sha((HERE/"PROTOCOL.md").read_bytes()).hex(),payload=payload,selector=selector,
                trials_per_object_null=TRIALS,seed=SEED,comparisons=12,controls=controls,records=records,
                limitations="Fixed historical groups and marker cuts; conditional permutations preserve legal support and selector contingency. Post-exploration diagnostic, no global significance or decoding claim.")
    (HERE/"order_report.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    main()
