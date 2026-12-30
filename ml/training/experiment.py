import sys
from .fit import train

if __name__=="__main__":
    if sys.argv[1]=="prepare_ablation":
        from .ablation import build
        build()
    else:
        train(sys.argv[1])
