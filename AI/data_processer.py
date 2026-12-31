import pandas as pd
import numpy as np

df = pd.read_csv("data/master.csv")
print("Cleaning started🧹")

print("Dropping duplicates...")
df = df.drop_duplicates()


def replace_nans(col):
    df[col] = df[col].replace(
        {
            "---": np.nan,
            "-": np.nan,
            "--": np.nan,
            "": np.nan,
            "nan": np.nan,
            "None": np.nan,
        }
    )


print("Replacing NaNs...")
for i in df.columns:
    replace_nans(i)

print("Converting dates...")
df["date"] = pd.to_datetime(df["date"])
df["red_f_date_of_birth"] = pd.to_datetime(df["red_f_date_of_birth"])
df["blue_f_date_of_birth"] = pd.to_datetime(df["blue_f_date_of_birth"])

print("Checking result...")
df["result"] = np.select(
    [
        (df["method"] == "Could Not Continue") | (df["method"] == "Overturned"),
        df["red_id"] == df["winner_id"],
        df["blue_id"] == df["winner_id"],
    ],
    [3, 0, 1],
    default=2,
)


def make_fighter_rows(side, opponent):
    print("Grouping fights by fighter...")
    side_columns = {
        f"{side}_id": "fighter_id",
        f"{side}_name": "name",
        f"{side}_f_wins": "wins",
        f"{side}_f_losses": "losses",
        f"{side}_f_draws": "draws",
        f"{side}_f_date_of_birth": "dob",
        f"{side}_f_height": "height",
        f"{side}_f_reach": "reach",
        f"{side}_f_stance": "stance",
        f"{side}_f_date_of_birth": "dob",
        f"{side}_knockdowns": "knockdowns",
        f"{side}_sig_str_landed": "sig_str_landed",
        f"{side}_sig_str_att": "sig_str_att",
        f"{side}_sig_str_acc": "sig_str_acc",
        f"{side}_total_str_landed": "total_str_landed",
        f"{side}_total_str_att": "total_str_att",
        f"{side}_takedowns_landed": "takedowns_landed",
        f"{side}_takedowns_att": "takedowns_att",
        f"{side}_takedown_defence": "takedown_def",
        f"{side}_sub_att": "sub_att",
        f"{opponent}_sig_str_landed": "b_sig_str_landed",
        f"{opponent}_sig_str_att": "b_sig_str_att",
        f"{opponent}_takedowns_landed": "b_takedown_landed",
        f"{opponent}_takedowns_att": "b_takedown_att",
    }

    common_columns = [
        "fight_id",
        "date",
        "result",
        "round",
        "time",
        "time_format",
        "location",
    ]

    rename_columns = {
        **side_columns,
        "name": "e_name",
    }

    columns = common_columns + list(side_columns)
    result = (
        df.loc[df[f"{side}_id"].notna(), columns].rename(columns=rename_columns).copy()
    )
    if side == "blue":
        result["result"] = result["result"].replace({0: 1, 1: 0})

    result["corner"] = side

    return result


fights_by_id = pd.concat(
    [
        make_fighter_rows("red", "blue"),
        make_fighter_rows("blue", "red"),
    ],
    ignore_index=True,
)


def calc_octagon_time(sorted_df, mask):
    format = (
        sorted_df.loc[mask, "time_format"]
        .str.split()
        .str[-1]
        .str.strip("()")
        .str.split("-")
    )

    base_round_time = pd.to_numeric(format.str[0])
    extra_round_time = pd.to_numeric(format.str[1])

    mins_secs = sorted_df.loc[mask, "time"].str.split(":")
    mins = (
        pd.to_numeric(mins_secs.str[0], errors="coerce")
        + pd.to_numeric(mins_secs.str[1], errors="coerce") / 60
    )

    more_than_one = mask & (sorted_df["round"] > 1)
    only_one = mask & (sorted_df["round"] == 1)

    sorted_df.loc[more_than_one, "octagon_time"] = (
        base_round_time
        + (sorted_df.loc[more_than_one, "round"] - 2) * extra_round_time
        + mins
    )
    sorted_df.loc[only_one, "octagon_time"] = mins

    return sorted_df[mask]


def set_stats(df):
    print("Calculating statistics before fight...")

                        
    sorted_df = df.sort_values(by=["fighter_id", "date"], ascending=False)
    sorted_df["win_"] = (sorted_df["result"] == 0).astype(int)
    sorted_df["loss_"] = (sorted_df["result"] == 1).astype(int)
    sorted_df["draw_"] = (sorted_df["result"] == 2).astype(int)

    sorted_df["wins"] -= sorted_df.groupby("fighter_id")["win_"].cumsum()
    sorted_df["losses"] -= sorted_df.groupby("fighter_id")["loss_"].cumsum()
    sorted_df["draws"] -= sorted_df.groupby("fighter_id")["draw_"].cumsum()

                                          
    fmt = sorted_df["time_format"].astype("string")
    one_rounder_without_extra_time = (
        fmt.str.startswith("1 Rnd", na=False)
        & ~fmt.str.contains("+", regex=False, na=False)
    ) | fmt.eq("No Time Limit")

    mins_secs = sorted_df.loc[one_rounder_without_extra_time, "time"].str.split(":")

    mins = (
        pd.to_numeric(mins_secs.str[0], errors="coerce")
        + pd.to_numeric(mins_secs.str[1], errors="coerce") / 60
    )

    sorted_df.loc[one_rounder_without_extra_time, "octagon_time"] = mins

                                               
    mul_rounder_without_extra_time = (
        ~fmt.str.startswith("1 Rnd", na=False)
        & ~fmt.str.contains("+", regex=False, na=False)
        & ~fmt.eq("No Time Limit")
    )
    calc_octagon_time(sorted_df, mul_rounder_without_extra_time)

                                       
    one_rounder_with_extra_time = (
        fmt.str.startswith("1 Rnd", na=False)
        & fmt.str.contains("+", regex=False, na=False)
        & ~fmt.eq("No Time Limit")
    )
    calc_octagon_time(sorted_df, one_rounder_with_extra_time)

                                            
    mul_rounder_with_extra_time = (
        ~fmt.str.startswith("1 Rnd", na=False)
        & fmt.str.contains("+", regex=False, na=False)
        & ~fmt.eq("No Time Limit")
    )
    calc_octagon_time(sorted_df, mul_rounder_with_extra_time)

                        
    sorted_df["num_of_fights"] = 1
    sorted_df["fights_sum"] = sorted_df.groupby("fighter_id")[
        "num_of_fights"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["oct_time_sum"] = sorted_df.groupby("fighter_id")[
        "octagon_time"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["sig_str_sum"] = sorted_df.groupby("fighter_id")[
        "sig_str_landed"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["sig_str_att_sum"] = sorted_df.groupby("fighter_id")[
        "sig_str_att"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["sig_str_abs_sum"] = sorted_df.groupby("fighter_id")[
        "b_sig_str_landed"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["opp_sig_str_att_sum"] = sorted_df.groupby("fighter_id")[
        "b_sig_str_att"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["takedowns_landed_sum"] = sorted_df.groupby("fighter_id")[
        "takedowns_landed"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["takedowns_att_sum"] = sorted_df.groupby("fighter_id")[
        "takedowns_att"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["opp_takedowns_landed_sum"] = sorted_df.groupby("fighter_id")[
        "b_takedown_landed"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["opp_takedowns_att_sum"] = sorted_df.groupby("fighter_id")[
        "b_takedown_att"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["sub_att_sum"] = sorted_df.groupby("fighter_id")["sub_att"].transform(
        lambda x: x[::-1].cumsum().shift(1)[::-1]
    )

    sorted_df["knockdowns_sum"] = sorted_df.groupby("fighter_id")[
        "knockdowns"
    ].transform(lambda x: x[::-1].cumsum().shift(1)[::-1])

    sorted_df["sig_str_per_min"] = sorted_df["sig_str_sum"] / sorted_df["oct_time_sum"]
    sorted_df["sig_str_acc"] = sorted_df["sig_str_sum"] / sorted_df["sig_str_att_sum"]
    sorted_df["sig_str_abs_per_min"] = (
        sorted_df["sig_str_abs_sum"] / sorted_df["oct_time_sum"]
    )
    sorted_df["sig_str_def"] = 1 - (
        sorted_df["sig_str_abs_sum"] / sorted_df["opp_sig_str_att_sum"]
    )
    sorted_df["takedowns_per_fight"] = (
        sorted_df["takedowns_landed_sum"] / sorted_df["fights_sum"]
    )
    sorted_df["takedown_acc"] = (
        sorted_df["takedowns_landed_sum"] / sorted_df["takedowns_att_sum"]
    )
    sorted_df["takedown_def"] = 1 - (
        sorted_df["opp_takedowns_landed_sum"] / sorted_df["opp_takedowns_att_sum"]
    )
    sorted_df["sub_atts_per_15_mins"] = (
        sorted_df["sub_att_sum"] / sorted_df["oct_time_sum"]
    ) * 15

    sorted_df["knockdowns_per_15_mins"] = (
        sorted_df["knockdowns_sum"] / sorted_df["oct_time_sum"]
    ) * 15

    sorted_df = sorted_df.drop(
        [
            "win_",
            "loss_",
            "draw_",
            "time_format",
            "sig_str_landed",
            "sig_str_att",
            "total_str_landed",
            "total_str_att",
            "takedowns_landed",
            "takedowns_att",
            "sub_att",
            "b_sig_str_landed",
            "b_sig_str_att",
            "b_takedown_landed",
            "b_takedown_att",
            "num_of_fights",
            "octagon_time",
            "sig_str_sum",
            "sig_str_att_sum",
            "sig_str_abs_sum",
            "opp_sig_str_att_sum",
            "takedowns_landed_sum",
            "takedowns_att_sum",
            "opp_takedowns_landed_sum",
            "opp_takedowns_att_sum",
            "sub_att_sum",
            "knockdowns",
            "knockdowns_sum",
        ],
        axis=1,
    )

    reds = sorted_df.loc[sorted_df["corner"].eq("red")].set_index("fight_id")
    blues = sorted_df.loc[sorted_df["corner"].eq("blue")].set_index("fight_id")

    reds = reds.drop(["corner", "round", "time"], axis=1).add_prefix("red_")
    blues = blues.drop(
        ["date", "result", "round", "time", "corner", "location"],
        axis=1,
    ).add_prefix("blue_")

    final_df = reds.join(blues, how="inner", validate="one_to_one")
    final_df = final_df.rename(
        columns={
            "red_date": "date",
            "red_result": "result",
            "red_round": "round",
            "red_location": "location",
        }
    )

    return final_df


df = set_stats(fights_by_id)

print("Formatting columns...")
df["location"] = df["location"].str.split(", ").str[-1]

df["red_age"] = np.floor((df["date"] - df["red_dob"]).dt.days / 365)
df["blue_age"] = np.floor((df["date"] - df["blue_dob"]).dt.days / 365)
df["age_diff"] = df["red_age"] - df["blue_age"]

df = df.drop(["red_dob", "blue_dob"], axis=1)


def height_to_inch(col):
    first_part = pd.to_numeric(df[col].str.split().str[0].str.split("'").str[0]) * 12
    second_part = pd.to_numeric(df[col].str.split().str[1].str.split('"').str[0])

    inches = first_part + second_part

    df[col] = inches


height_to_inch("red_height")
height_to_inch("blue_height")

df["height_diff"] = df["red_height"] - df["blue_height"]


def reach_to_inch(col):
    df[col] = pd.to_numeric(df[col].str.split('"').str[0])


reach_to_inch("red_reach")
reach_to_inch("blue_reach")

df["reach_diff"] = df["red_reach"] - df["blue_reach"]

df = df.reset_index()
df.to_csv("data/cleaned.csv", index=False)
print("Saved to csv✅")
