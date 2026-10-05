import pandas as pd
import numpy as np
import scipy.stats as stats
import os
import matplotlib.pyplot as plt
import seaborn as sns

# Create output dir
os.makedirs('outputs/audit/phase_3b_missing_wilayah', exist_ok=True)

# Load dataset
df = pd.read_csv('dataset/processed/dataset_jemaat_final.csv')

# 1. Validasi missingness
total_rows = len(df)
wilayah_missing = df['Wilayah'].isna().sum()
wilayah_filled = total_rows - wilayah_missing
pct_missing = wilayah_missing / total_rows * 100

duplicate_nomor = df['Nomor'].duplicated().sum()

# Check for empty strings or other representations
empty_strings = df['Wilayah'].isin(['', ' ', 'NULL', '-']).sum()

print("=== A. Dataset validation & B. Missingness summary ===")
print(f"Total Rows: {total_rows}")
print(f"Wilayah Missing: {wilayah_missing} ({pct_missing:.2f}%)")
print(f"Wilayah Terisi: {wilayah_filled} ({100-pct_missing:.2f}%)")
print(f"Duplicate Nomor: {duplicate_nomor}")
print(f"Other missing reps (empty, NULL, etc): {empty_strings}")

# Define missing vs non-missing groups
df['Wilayah_Missing'] = df['Wilayah'].isna()

# 2. Bandingkan target
print("\n=== C. Target distribution comparison ===")
target_comp = pd.crosstab(df['Wilayah_Missing'], df['Risiko_Turun'], margins=True)
target_pct = pd.crosstab(df['Wilayah_Missing'], df['Risiko_Turun'], normalize='index') * 100
print("Counts:")
print(target_comp)
print("\nPercentages:")
print(target_pct)
risk_rate_missing = target_pct.loc[True, 1] if 1 in target_pct.columns else 0
risk_rate_filled = target_pct.loc[False, 1] if 1 in target_pct.columns else 0
print(f"\nRisk rate missing: {risk_rate_missing:.2f}%")
print(f"Risk rate non-missing: {risk_rate_filled:.2f}%")
print(f"Absolute diff: {abs(risk_rate_missing - risk_rate_filled):.2f} pp")

# 3. Bandingkan Gender
print("\n=== D. Gender comparison ===")
gender_comp = pd.crosstab(df['Wilayah_Missing'], df['Gender'], margins=True)
gender_pct = pd.crosstab(df['Wilayah_Missing'], df['Gender'], normalize='index') * 100
print("Counts:")
print(gender_comp)
print("\nPercentages:")
print(gender_pct)

# 4. Bandingkan fitur historis
print("\n=== E. Historical attendance comparison ===")
attendance_cols = ['Total_Hadir_2024', 'Total_Hadir_2025']
stats_df = df.groupby('Wilayah_Missing')[attendance_cols].describe()
print(stats_df.to_string())

for col in attendance_cols:
    zero_missing = (df[df['Wilayah_Missing']][col] == 0).sum()
    zero_filled = (df[~df['Wilayah_Missing']][col] == 0).sum()
    print(f"\nZero attendance in {col}:")
    print(f"Missing group: {zero_missing} ({zero_missing/wilayah_missing*100:.2f}%)")
    print(f"Filled group: {zero_filled} ({zero_filled/wilayah_filled*100:.2f}%)")

# 5. Analisis kombinasi
print("\n=== Analisis kombinasi yang relevan ===")
comb_summary = df.groupby(['Wilayah_Missing', 'Risiko_Turun', 'Gender']).size().reset_index(name='Count')
print(comb_summary.to_string())

# 6. Uji statistik
print("\n=== F. Statistical tests ===")
# Chi-square for Target
contingency_target = pd.crosstab(df['Wilayah_Missing'], df['Risiko_Turun'])
chi2_target, p_target, dof_target, expected_target = stats.chi2_contingency(contingency_target)
print(f"Chi-square test for Target vs Missingness:")
print(f"H0: Risiko_Turun independent of Wilayah missingness")
print(f"H1: Risiko_Turun associated with Wilayah missingness")
print(f"p-value = {p_target:.4f}")

# Chi-square for Gender
contingency_gender = pd.crosstab(df['Wilayah_Missing'], df['Gender'])
chi2_gender, p_gender, dof_gender, expected_gender = stats.chi2_contingency(contingency_gender)
print(f"\nChi-square test for Gender vs Missingness:")
print(f"H0: Gender independent of Wilayah missingness")
print(f"H1: Gender associated with Wilayah missingness")
print(f"p-value = {p_gender:.4f}")

# Mann-Whitney U for Attendance
m_group = df[df['Wilayah_Missing']]
f_group = df[~df['Wilayah_Missing']]
for col in attendance_cols:
    stat, p = stats.mannwhitneyu(m_group[col], f_group[col], alternative='two-sided')
    print(f"\nMann-Whitney U test for {col}:")
    print(f"H0: Distribution of {col} is the same across missing and filled Wilayah")
    print(f"H1: Distribution differs")
    print(f"p-value = {p:.4f}")

# Export summary to CSV
summary_output = pd.DataFrame({
    'Metric': ['Total Data', 'Missing Wilayah', 'Risk Rate Missing', 'Risk Rate Non-Missing', 'P-value Target (Chi2)', 'P-value 2024 (MWU)', 'P-value 2025 (MWU)'],
    'Value': [total_rows, wilayah_missing, risk_rate_missing, risk_rate_filled, p_target, stats.mannwhitneyu(m_group['Total_Hadir_2024'], f_group['Total_Hadir_2024'])[1], stats.mannwhitneyu(m_group['Total_Hadir_2025'], f_group['Total_Hadir_2025'])[1]]
})
summary_output.to_csv('outputs/audit/phase_3b_missing_wilayah/missing_wilayah_audit.csv', index=False)

# Make some simple visualizations
plt.figure(figsize=(10, 5))
sns.boxplot(x='Wilayah_Missing', y='Total_Hadir_2025', data=df)
plt.title('Distribution of Total_Hadir_2025 by Wilayah Missingness')
plt.savefig('outputs/audit/phase_3b_missing_wilayah/boxplot_2025.png')
plt.close()
