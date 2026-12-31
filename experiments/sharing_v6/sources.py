"""Read only the pinned public archives. No network access or model calls."""
import gzip
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from experiments.sharing_v2.design import sha

SOURCES = {
    "beans": "https://archive.ics.uci.edu/static/public/602/dry+bean+dataset.zip",
    "pen": "https://archive.ics.uci.edu/static/public/81/pen+based+recognition+of+handwritten+digits.zip",
    "sat": "https://archive.ics.uci.edu/static/public/146/statlog+landsat+satellite.zip",
    "forest": "https://archive.ics.uci.edu/static/public/31/covertype.zip"
}
HASHES = {
    'beans':'0a64eff5be87f48c3dbbfc0a12a56c5d5b5167ef8e61cd45d69b3e7c7130c06f',
    'pen':'1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64',
    'sat':'7c54e0e11c872a1b0b647da370d596dcb06746159cce4121d92ccd70b7d7ce3c',
    'forest':'89a975c2457cd48e824238ae43c5a3cb762e42c4b4078d9b44a4514055105f6d',
}


def read_source(root,name):
    path=Path(root)/(name+'_v1.zip')
    assert sha(path.read_bytes())==HASHES[name]
    with ZipFile(path) as z:
        if name=='beans':
            df=pd.read_excel(io.BytesIO(z.read('DryBeanDataset/Dry_Bean_Dataset.xlsx')),engine='openpyxl')
        elif name=='forest':
            df=pd.read_csv(io.BytesIO(gzip.decompress(z.read('covtype.data.gz'))),header=None)
        else:
            sep,names=((',',('pendigits.tra','pendigits.tes')) if name=='pen'
                       else (r'\s+',('sat.trn','sat.tst')))
            df=pd.concat([pd.read_csv(io.BytesIO(z.read(f)),sep=sep,header=None) for f in names],
                         ignore_index=True)
    assert not df.isna().any().any()
    # Remove all nonunique feature vectors, including conflicting labels.
    keep=~df.iloc[:,:-1].duplicated(keep=False)
    raw=df.loc[keep]
    return raw.iloc[:,:-1].to_numpy(dtype=float),raw.iloc[:,-1].astype(str).to_numpy(),raw.index.to_numpy()
