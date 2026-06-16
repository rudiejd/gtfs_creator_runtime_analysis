import marimo

__generated_with = "0.18.4"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import polars as pl
    import altair as alt
    return alt, mo, pl


@app.cell
def _(mo):
    mo.md(r"""
    # GTFS Creator runtime analysis

    Command to pull CI runs:

    ```bash
    ❯ gh run list --workflow .github/workflows/ci.yml \
                  --repo mbta/gtfs_creator \
                  --json startedAt,updatedAt \
                  --status success \
                  --limit 10000 \
                  --created "2025-06-01..2025-12-12" > ci_runs.json
    ```

    I needed two different runs because the limit on the list API endpoint is 10,000
    """)
    return


@app.cell
def _(ci_runs_df_jun_to_dec):
    ci_runs_df_jun_to_dec
    return


@app.cell
def _(alt, mo, pl):
    def workflow_json_to_df(json_file_name: str):
        ci_runs_df = pl.read_json(json_file_name)
        ci_runs_df = ci_runs_df.with_columns(pl.col("startedAt").str.to_datetime(time_zone="UTC").alias("start"), pl.col("updatedAt").str.to_datetime(time_zone="UTC").alias("end"))
        ci_runs_df = ci_runs_df.with_columns((pl.col("end") - pl.col("start")).dt.total_minutes().alias("time_elapsed"))
        # filter outliers
        ci_runs_df = ci_runs_df.filter(pl.col("time_elapsed") <= 120)
        ci_runs_df = ci_runs_df.filter(pl.col("start").dt.year() >= 2025)

        return ci_runs_df

    ci_runs_df = workflow_json_to_df("./ci_runs.json")

    chart = alt.Chart(ci_runs_df).mark_line().encode(x="start", y="time_elapsed")
    chart = chart + chart.transform_window(
        rolling_mean='mean(time_elapsed)',
        frame=[-15, 15]
    ).mark_line(color="red").encode(x="start", y="rolling_mean:Q")

    mo.ui.altair_chart(chart)
    return ci_runs_df, workflow_json_to_df


@app.cell
def _(ci_runs_df):
    # how much time have we spent on GTFS creator builds?
    ci_runs_df["time_elapsed"].sum() / 60 / 8
    return


@app.cell
def _(workflow_json_to_df):
    deploy_prod_runs_df = workflow_json_to_df("./gtfs_creator_prod_deploy_runs.json")
    # how much time have we spent waiting for GTFS creator on prod deploys?
    deploy_prod_runs_df["time_elapsed"].sum() / 60
    # answer: 22 hours
    return (deploy_prod_runs_df,)


@app.cell
def _(deploy_prod_runs_df, workflow_json_to_df):
    deploy_dev_runs_df = workflow_json_to_df("./gtfs_creator_dev_deploy_runs.json")
    deploy_prod_runs_df["time_elapsed"].sum() / 60
    # answer: 22 hours
    return


if __name__ == "__main__":
    app.run()
