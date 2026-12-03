from pathlib import Path
import json, warnings
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.naive_bayes import GaussianNB
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss, confusion_matrix
from sklearn.base import clone
warnings.filterwarnings('ignore')
OUT=Path(__file__).parent
df=pd.read_csv(OUT.parent/'8. Linear-models/data/heart.csv')
num=['age','trestbps','chol','thalach','oldpeak']; cat=['sex','cp','fbs','restecg','exang','slope','ca','thal']; features=num+cat
X=df[features];y=df.heart_disease_present
dev,test=train_test_split(np.arange(len(df)),test_size=.2,stratify=y,random_state=2026)
X=X.iloc[dev];y=y.iloc[dev]
pre=ColumnTransformer([('num',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),num),('cat',make_pipeline(SimpleImputer(strategy='most_frequent'),OneHotEncoder(handle_unknown='ignore',sparse_output=False)),cat)])
models={'Logistic':make_pipeline(clone(pre),LogisticRegression(max_iter=3000)),'LDA':make_pipeline(clone(pre),LinearDiscriminantAnalysis()),'Gaussian NB':make_pipeline(clone(pre),GaussianNB())}
def metric(y,p,t=.5):
 tn,fp,fn,tp=confusion_matrix(y,p>=t,labels=[0,1]).ravel()
 return dict(AUC=roc_auc_score(y,p),AP=average_precision_score(y,p),Brier=brier_score_loss(y,p),LogLoss=log_loss(y,p),TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp),Sensitivity=tp/(tp+fn),Specificity=tn/(tn+fp),Cost=int(5*fn+fp))
cv=StratifiedKFold(5,shuffle=True,random_state=2026)
pred={k:cross_val_predict(m,X,y,cv=cv,method='predict_proba')[:,1] for k,m in models.items()}
base=np.zeros(len(y))
for tr,va in cv.split(X,y):base[va]=y.iloc[tr].mean()
pred['Baseline']=base
rows=[dict(Model=k,**metric(y,p)) for k,p in pred.items()]
thresholds=[dict(threshold=t,**metric(y,pred['Logistic'],t)) for t in np.arange(.1,1,.1)]
pd.DataFrame(rows).to_csv(OUT/'model_metrics.csv',index=False)
pd.DataFrame(thresholds).to_csv(OUT/'threshold_metrics.csv',index=False)
fit=models['Logistic'].fit(X,y); names=fit[0].get_feature_names_out(); coef=fit[1].coef_[0]
coefs=pd.DataFrame({'feature':names,'beta':coef,'OR':np.exp(coef)});coefs.to_csv(OUT/'coefficients.csv',index=False)
# Stability on a fixed internal validation set; never uses locked test.
tr,va=train_test_split(np.arange(len(X)),test_size=.25,stratify=y,random_state=2026)
rng=np.random.default_rng(2026);Xs=X.copy();Xs['age_repeat']=Xs.age+rng.normal(0,.25,len(X))
pre2=ColumnTransformer([('num',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),num+['age_repeat']),('cat',make_pipeline(SimpleImputer(strategy='most_frequent'),OneHotEncoder(handle_unknown='ignore',sparse_output=False)),cat)])
st=[]
for label,xx,pr in [('Original',X,pre),('AgeRepeat',Xs,pre2)]:
 probs=[];betas=[]
 for b in range(100):
  ix=rng.choice(tr,len(tr),replace=True)
  m=make_pipeline(clone(pr),LogisticRegression(max_iter=3000)).fit(xx.iloc[ix],y.iloc[ix])
  probs.append(m.predict_proba(xx.iloc[va])[:,1]);betas.append(m[1].coef_[0,0])
 a=np.array(probs);st.append(dict(model=label,mean_probability_sd=float(a.std(axis=0,ddof=1).mean()),age_beta_sd=float(np.std(betas,ddof=1)),age_beta_low=float(np.quantile(betas,.025)),age_beta_high=float(np.quantile(betas,.975)),flip_fraction=float(np.mean((a>=.5).any(axis=0)&(a<.5).any(axis=0)))))
audit=dict(n=len(df),positive=int(df.heart_disease_present.sum()),dev=len(dev),test=len(test),dev_positive=int(y.sum()),missing=df[features].isna().sum().to_dict(),zeros=(df[num]==0).sum().to_dict(),duplicates=int(df[features+['heart_disease_present']].duplicated().sum()),repeated_record=int(df.record_id.duplicated().sum()),q=len(names),levels={c:sorted(X[c].dropna().unique().tolist()) for c in cat},metrics=rows,thresholds=thresholds,coefficients=coefs.to_dict('records'),stability=st,versions=__import__('sklearn').__version__)
(OUT/'results.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(audit,ensure_ascii=False,indent=2))
