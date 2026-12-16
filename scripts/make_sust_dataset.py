'''
Script file to only run once: produces joined dataset table needed for our game
'''

# data\ust_building_coordinates.csv c (all)
# JOIN on c."Building" = n."Short Name"
# data\ust-clear building names.csv n ("Full Name")
# JOIN ON n."Short Name" = ea.location_name
# data\ust_energy_assets.csv ea ("designation or feature", "year_or_opening", "asset_role")

import pandas as pd

#wanted_buildings=["OSS", "Anderson", "Library", "Schoenecker", "Admissions", "OWS", "ARC", "FreyHall", "BradyHall", "Murray", "LPArena", "SchoeneckerHall"]
wanted_buildings=["Library", "Anderson","Schoenecker", "OWS", "FreyHall", "BradyHall", "LPArena", "SchoeneckerHall"]
wanted_columns=["Full Name", "Latitude", "Longitude", "asset_role", "designation_or_feature", "year_or_opening"]

df_coordinates = pd.read_csv("../data/ust_building_coordinates.csv")
df_buildings = pd.read_csv("../data/ust_clear_building_names.csv")
df_assets = pd.read_csv("../data/ust_energy_assets.csv")

df_merge1 = pd.merge(df_coordinates, df_buildings, left_on="Building", right_on="Short Name", how="left")
df_merge2 = pd.merge(df_merge1, df_assets, left_on="Full Name", right_on="location_name", how="left").set_index("Short Name")
df_final = df_merge2.loc[wanted_buildings,wanted_columns]

print(df_final)
df_final.to_csv("../data/final_sust_dataset.csv")