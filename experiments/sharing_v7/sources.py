"""Immutable input readers. No data downloads or extraction to disk."""
from pathlib import Path
import gzip
import io
import subprocess
from zipfile import ZipFile

import numpy as np
import pandas as pd

from experiments.sharing_v2.design import sha

UCI='https://archive.ics.uci.edu/static/public/'
FASHION='https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/'
FILES={
 'optical_v1.zip':(UCI+'80/optical+recognition+of+handwritten+digits.zip',
                '0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0'),
 'spoken_v1.zip':(UCI+'54/isolet.zip',
                'fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053'),
 'letters_v1.zip':(UCI+'59/letter+recognition.zip',
                '3b5f07a334697b6cace4fbae22940393a18fee596e73f68d97ce5973d52dc60f'),
 't10k-images-idx3-ubyte.gz':(FASHION+'t10k-images-idx3-ubyte.gz',
                '346e55b948d973a97e58d2351dde16a484bd415d4595297633bb08f03db6a073'),
 't10k-labels-idx1-ubyte.gz':(FASHION+'t10k-labels-idx1-ubyte.gz',
                '67da17c76eaffca5446c3361aaab5c3cd6d1c2608764d35dfb1850b086bf8dd5')
}


def data(root,name):
    def source(f):
        b=(Path(root)/f).read_bytes()
        assert sha(b)==FILES[f][1]
        return b
    if name=='fashion':
        imgs=gzip.decompress(source('t10k-images-idx3-ubyte.gz'))
        labels=gzip.decompress(source('t10k-labels-idx1-ubyte.gz'))
        x=np.frombuffer(imgs[16:],np.uint8).reshape(10000,7,4,7,4).mean(axis=(2,4)).reshape(-1,49)
        y=np.frombuffer(labels[8:],np.uint8).astype(str)
    else:
        with ZipFile(io.BytesIO(source(name+'_v1.zip'))) as z:
            paths={'optical':['optdigits.tra','optdigits.tes'],
                   'spoken':['isolet1+2+3+4.data.Z','isolet5.data.Z'],
                   'letters':['letter-recognition.data']}[name]
            chunks=[]
            for path in paths:
                raw=z.read(path)
                if path.endswith('.Z'):
                    raw=subprocess.check_output(['gzip','-dc'],input=raw)
                chunks.append(pd.read_csv(io.BytesIO(raw),header=None))
            df=pd.concat(chunks,ignore_index=True)
            tag=df.pop(0 if name=='letters' else df.shape[1]-1)
            y=tag.astype(str).to_numpy()
            x=df.to_numpy(dtype=float)
    assert len(x)==len(y) and np.isfinite(x).all()
    unique=~pd.DataFrame(x).duplicated(keep=False).to_numpy()
    return x[unique],y[unique],np.flatnonzero(unique)
