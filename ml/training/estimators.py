from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier,RandomForestClassifier
from xgboost import XGBClassifier
from ml.training.data import c
from ml.inference.verify import Prep


def candidate(name,pilot=False):
    seed = c.RANDOM_SEED
    if name.startswith("lr"):
        model = LogisticRegression(C=1.,solver="lbfgs",max_iter=350,tol=1e-6,random_state=seed)
        return Prep(True,name=="lr_ind",name=="lr_drop"),model
    if name=="hist":
        model = HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=31,min_samples_leaf=60,
            learning_rate=.09,l2_regularization=2.,max_bins=128,early_stopping=False,random_state=seed)
    elif name.startswith("xgb"):
        model = XGBClassifier(n_estimators=160,max_depth=5 if name=="xgb" else 7,
            learning_rate=.1 if name=="xgb" else .07,tree_method="hist",device="cpu",
            max_bin=128,subsample=.85,colsample_bytree=.85,min_child_weight=10,reg_lambda=3.,
            n_jobs=3,eval_metric="auc",random_state=seed,early_stopping_rounds=None if pilot else 15)
    elif name=="forest":
        model = RandomForestClassifier(n_estimators=48,max_depth=14,min_samples_leaf=32,
            max_features="sqrt",max_samples=.25,n_jobs=2,random_state=seed)
    else:
        raise ValueError(name)
    return Prep(False),model
