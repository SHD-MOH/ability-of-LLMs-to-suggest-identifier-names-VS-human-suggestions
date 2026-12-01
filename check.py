import pandas as pd

df = pd.read_csv("Results/results.csv")
print(df.groupby("dataset").size())