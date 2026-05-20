#%%
import pandas as pd
import numpy as np
import time

#%%
def get_data(size = 100_000):
    df = pd.DataFrame()
    df['age'] = np.random.randint(18, 90, size)
    df['time_in_bed'] = np.random.randint(0, 9, size)
    df['pct_sleeping'] = np.random.rand(size)
    df['favourite_food'] = np.random.choice(['pizza', 'pasta', 'salad'], size)
    df['hate_food'] = np.random.choice(['broccoli', 'brussels','sprouts'], size)
    return df

# %%
def reward_cal(row):
    if row['age'] > 90:
        return row['favourite_food']
    if (row['time_in_bed'] > 5) and (row['pct_sleeping'] > 0.5):
        return row['favourite_food']
    return row['hate_food']

# %%
df = get_data()
# %%
# Apply the reward_cal function to each row of the DataFrame
for index, row in df.iterrows():
    df.loc[index, 'reward'] = reward_cal(row)
# %%
# Alternatively, you can use the apply method for better performance:
df['reward'] = df.apply(reward_cal, axis=1)
# %%
# Level 3 - Vectorized implementation
conditions = [
    (df['age'] > 90),
    (df['time_in_bed'] > 5) & (df['pct_sleeping'] > 0.5)
]
choices = [df['favourite_food'], df['favourite_food']]
df['reward'] = np.select(conditions, choices, default=df['hate_food'])

