### this script checks the number of variable names extracted from each dataset and prints the results to the console
import pandas as pd

df = pd.read_csv("Results/results.csv")
print(df.groupby("dataset").size())