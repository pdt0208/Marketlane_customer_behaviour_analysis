"""Reproducible MarketLane customer-month analysis and offline model."""
from pathlib import Path
import warnings
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT

def load(name, dates=()):
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=list(dates))

def main():
    customers = load("customers", ("registered_at",))
    orders = load("orders", ("placed_at", "status_updated_at"))
    items = load("order_items")
    deliveries = load("deliveries", ("shipped_at", "promised_delivery_at", "delivered_at"))
    sessions = load("app_sessions", ("started_at",)).drop_duplicates("session_id")
    tickets = load("support_tickets", ("opened_at", "resolved_at"))
    feedback = load("customer_feedback", ("submitted_at",))
    outreach = load("service_outreach", ("contacted_at",))
    products, warehouses = load("products"), load("warehouses", ("opened_at",))
    tables = dict(customers=customers, orders=orders, order_items=items, deliveries=deliveries,
                  app_sessions=sessions, support_tickets=tickets, customer_feedback=feedback,
                  service_outreach=outreach, products=products, warehouses=warehouses)
    inventory = pd.DataFrame([{"table":k,"rows":len(v),"columns":len(v.columns),
        "duplicate_rows":int(v.duplicated().sum()),"null_cells":int(v.isna().sum().sum())} for k,v in tables.items()])
    inventory.to_csv(OUT/"table_inventory.csv",index=False)
    # One row per order before any line-item join.
    order_value = items.groupby("order_id",as_index=False).agg(order_amount=("line_total_inr","sum"), units=("quantity","sum"))
    ol = orders.merge(order_value,on="order_id",how="left",validate="one_to_one")
    target_orders = ol[(ol.order_status=="DELIVERED")].copy()
    target_orders["month"] = target_orders.placed_at.dt.to_period("M")
    targets = target_orders.groupby(["customer_id","month"],as_index=False).agg(
        purchase_frequency=("order_id","nunique"),purchase_amount=("order_amount","sum"))
    targets["purchased"] = (targets.purchase_frequency>0).astype(int)
    months = pd.period_range("2024-01","2025-12",freq="M")
    base=(customers[["customer_id","registered_at"]].assign(_k=1)
          .merge(pd.DataFrame({"month":months,"_k":1}),on="_k").drop(columns="_k"))
    base["month_start"]=base.month.dt.to_timestamp()
    base=base[(base.month.between(pd.Period("2024-07"),pd.Period("2025-12"))) & (base.registered_at<base.month_start)]
    base=base.merge(targets,on=["customer_id","month"],how="left",validate="one_to_one")
    base[["purchase_frequency","purchase_amount","purchased"]]=base[["purchase_frequency","purchase_amount","purchased"]].fillna(0)
    base[["purchase_frequency","purchased"]]=base[["purchase_frequency","purchased"]].astype(int)

    # Monthly event summaries are accumulated only from records observable before each cutoff.
    ol=ol.merge(deliveries[["order_id","delivered_at","days_late"]],on="order_id",how="left",validate="one_to_one")
    ol["placed_month"]=ol.placed_at.dt.to_period("M")
    ol["delivered_month"]=ol.delivered_at.dt.to_period("M")
    tickets["resolved_flag"]=tickets.resolved_at.notna().astype(int)
    items_prod=items.merge(products[["sku","category"]],on="sku",how="left",validate="many_to_one")
    category_units=items_prod.merge(orders[["order_id","customer_id","placed_at"]],on="order_id",validate="many_to_one")
    category_units["month"]=category_units.placed_at.dt.to_period("M")
    # For a given cutoff, features are computed from timestamped raw events, avoiding final status hindsight.
    feature_rows=[]
    # Aggregate once per prediction month (18 passes), rather than rescanning the raw tables per customer.
    for m in pd.period_range("2024-07","2025-12",freq="M"):
        cutoff=m.start_time
        hist=ol[(ol.placed_at<cutoff)&(ol.status_updated_at<cutoff)]
        good=hist[(hist.order_status=="DELIVERED")&(hist.delivered_at<cutoff)]
        g6=good[good.placed_at>=cutoff-pd.DateOffset(months=6)]
        pur=g6.groupby("customer_id").agg(delivered_orders_6m=("order_id","nunique"),delivered_sales_6m=("order_amount","sum"),avg_basket_6m=("order_amount","mean"))
        last=good.groupby("customer_id").placed_at.max()
        pur["days_since_purchase"]=(cutoff-last).dt.days
        dh=ol[ol.delivered_at.notna()&(ol.delivered_at<cutoff)&(ol.delivered_at>=cutoff-pd.DateOffset(months=3))]
        dh=dh.assign(late=(dh.days_late>0).astype(int)).groupby("customer_id").agg(deliveries_3m=("order_id","nunique"),late_deliveries_3m=("late","sum"))
        dh["late_rate_3m"]=dh.late_deliveries_3m/dh.deliveries_3m
        th=tickets[tickets.opened_at<cutoff]
        recent=th[th.opened_at>=cutoff-pd.DateOffset(months=3)].groupby("customer_id").size().rename("tickets_3m")
        opened=th[(th.resolved_at.isna())|(th.resolved_at>=cutoff)].groupby("customer_id").size().rename("open_tickets_at_start")
        fh=feedback[(feedback.submitted_at<cutoff)&(feedback.submitted_at>=cutoff-pd.DateOffset(months=6))].groupby("customer_id").rating_1_to_5.mean().rename("avg_rating_6m")
        sh=sessions[(sessions.started_at<cutoff)&(sessions.started_at>=cutoff-pd.DateOffset(months=1))].groupby("customer_id").agg(sessions_1m=("session_id","nunique"),cart_events_1m=("add_to_cart_events","sum"))
        oh=outreach[(outreach.contacted_at<cutoff)&(outreach.contacted_at>=cutoff-pd.DateOffset(months=3))].groupby("customer_id").outreach_id.nunique().rename("outreach_3m")
        f=pd.concat([pur,dh,recent,opened,fh,sh,oh],axis=1).reset_index().rename(columns={"index":"customer_id"})
        eligible=base[base.month==m][["customer_id","month","month_start"]]
        f=eligible.merge(f,on="customer_id",how="left",validate="one_to_one")
        feature_rows.append(f)
    features=pd.concat(feature_rows,ignore_index=True)
    df=base.merge(features,on=["customer_id","month","month_start"],validate="one_to_one")
    # No-history zeros are meaningful for counts; rating/basket/recency stay missing, with explicit history flags.
    df["has_purchase_history"]=(df.delivered_orders_6m>0).astype(int)
    df["has_rating_history"]=df.avg_rating_6m.notna().astype(int)
    count_cols=["delivered_orders_6m","delivered_sales_6m","deliveries_3m","late_deliveries_3m","late_rate_3m","tickets_3m","open_tickets_at_start","sessions_1m","cart_events_1m","outreach_3m"]
    df[count_cols]=df[count_cols].fillna(0)
    df["split"]=np.where(df.month<=pd.Period("2025-09"),"train","holdout")
    df.to_csv(OUT/"customer_month_features.csv",index=False)
    # EDA and outreach descriptive evidence.
    inv=inventory
    status=orders.groupby([orders.placed_at.dt.to_period("M"),"order_status"]).size().unstack(fill_value=0)
    status.to_csv(OUT/"monthly_order_status.csv")
    outreach_month=outreach.assign(month=outreach.contacted_at.dt.to_period("M")).groupby("month").agg(attempts=("outreach_id","nunique"),customers=("customer_id","nunique"))
    outreach_month["cost_inr"]=outreach_month.attempts*300; outreach_month["slots_used_pct"]=outreach_month.attempts/900*100
    outreach_month.to_csv(OUT/"outreach_baseline.csv")
    # Statistical and model sections run when the documented dependencies are installed.
    try:
        import statsmodels.api as sm
        from sklearn.metrics import roc_auc_score, confusion_matrix, precision_score, recall_score
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.pipeline import make_pipeline
        from sklearn.linear_model import LogisticRegression
        from scipy.stats import chi2_contingency, mannwhitneyu
        import json
        cols=["delivered_orders_6m","delivered_sales_6m","days_since_purchase","late_rate_3m","tickets_3m","open_tickets_at_start","avg_rating_6m","sessions_1m","cart_events_1m","outreach_3m"]
        tr=df[df.split=="train"]; te=df[df.split=="holdout"]
        # Training-only imputation and scaling, then statsmodels MLE Newton fit.
        med=tr[cols].median().fillna(0); mu=tr[cols].mean().fillna(0); sd=tr[cols].std().replace(0,1).fillna(1)
        Xtr=((tr[cols].fillna(med)-mu)/sd).replace([np.inf,-np.inf],0)
        Xte=((te[cols].fillna(med)-mu)/sd).replace([np.inf,-np.inf],0)
        Xtr=sm.add_constant(Xtr,has_constant="add"); Xte=sm.add_constant(Xte,has_constant="add")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit=sm.Logit(tr.purchased,Xtr).fit(method="newton",disp=False,maxiter=200)
        pred=fit.predict(Xte)
        # Baseline: prior purchases in last 6 months, evaluated on the same holdout.
        baseline=te.delivered_orders_6m.to_numpy(float)
        auc=float(roc_auc_score(te.purchased,pred)); bauc=float(roc_auc_score(te.purchased,baseline))
        threshold=float(tr.purchased.mean()); cls=(pred>=threshold).astype(int)
        coef=pd.DataFrame({"term":fit.params.index,"coef":fit.params.values,"std_err":fit.bse.values,"wald_z":fit.tvalues.values,"p_value":fit.pvalues.values})
        coef.to_csv(OUT/"model_coefficients.csv",index=False)
        bands=pd.qcut(pd.Series(pred,index=te.index),q=10,duplicates="drop")
        band_table=te.assign(score=pred,band=bands).groupby("band",observed=True).agg(n=("purchased","size"),purchase_rate=("purchased","mean"),mean_score=("score","mean"))
        band_table.to_csv(OUT/"holdout_score_bands.csv")
        # training period cohort table and inference examples.
        cohort=[]
        for col in ["delivered_orders_6m","late_rate_3m","tickets_3m","sessions_1m"]:
            q=pd.qcut(tr[col],q=4,duplicates="drop") if tr[col].nunique()>1 else tr[col]
            z=tr.assign(group=q).groupby("group",observed=True).agg(n=("purchased","size"),purchase_rate=("purchased","mean"),mean_frequency=("purchase_frequency","mean"),mean_amount=("purchase_amount","mean"))
            z.insert(0,"feature",col); z.to_csv(OUT/f"cohort_{col}.csv")
        summary={"train_rows":len(tr),"holdout_rows":len(te),"holdout_roc_auc":auc,"rule_baseline_roc_auc":bauc,
          "confusion_matrix":confusion_matrix(te.purchased,cls).tolist(),"precision":float(precision_score(te.purchased,cls,zero_division=0)),
          "recall":float(recall_score(te.purchased,cls,zero_division=0)),"train_purchase_rate":float(tr.purchased.mean()),"holdout_purchase_rate":float(te.purchased.mean()),
          "log_likelihood":float(fit.llf),"null_log_likelihood":float(fit.llnull),"lr_stat":float(fit.llr),"lr_pvalue":float(fit.llr_pvalue),"nobs":int(fit.nobs)}
        (OUT/"model_evaluation.json").write_text(json.dumps(summary,indent=2))
    except ImportError as e:
        print("Install statsmodels, scikit-learn, scipy to execute modeling section:",e)
    # Business-summary evidence and machine-readable feature dictionary.
    dictionary=[
      ("delivered_orders_6m","qualifying delivered orders placed in prior 6 calendar months; status_updated_at and delivered_at before cutoff"),
      ("delivered_sales_6m","line item sales from those orders; prior 6 months"),("avg_basket_6m","mean delivered order item value; prior 6 months"),
      ("days_since_purchase","days since most recent known delivered order placement"),("late_deliveries_3m","delivered late orders with delivered_at in prior 3 months"),
      ("late_rate_3m","late deliveries / delivered orders; prior 3 months"),("tickets_3m","tickets opened in prior 3 months"),
      ("open_tickets_at_start","tickets opened before cutoff and unresolved as-of cutoff"),("avg_rating_6m","ratings submitted in prior 6 months"),
      ("sessions_1m","deduplicated sessions started in prior month"),("cart_events_1m","add-to-cart events in sessions started in prior month"),
      ("outreach_3m","contacts in prior 3 months")]
    pd.DataFrame(dictionary,columns=["feature","definition_and_availability"]).to_csv(OUT/"feature_dictionary.csv",index=False)
    print("Wrote customer_month_features.csv",df.shape)

if __name__=="__main__": main()
