# Step 1.1: reproduce the framework selection funnel of the original study (107 -> 41 frameworks).
# Input: original_study/*.csv. Output: printed counts only.
# Run from the project root: python3 scripts/1_collect/1_filter_frameworks.py
import csv

print("Repository Metadata Filtering\n")
print(f"{'Filter Condition':30} {'Repository Count':>16}")

repos = list(csv.DictReader(open("original_study/mined_frameworks.csv")))
print(f"{'Mined from GitHub':30} {len(repos):>16}")     

repos = [r for r in repos if int(r["contributor_count"]) >= 2]
print(f"{'Contributor count >= 2':30} {len(repos):>16}")  

repos = [r for r in repos if int(r["star_count"]) >= 1000]
print(f"{'Star count >= 1000':30} {len(repos):>16}")      

repos = [r for r in repos if r["language"] == "Python"]
print(f"{'Language: Python':30} {len(repos):>16}")       

tested = list(csv.DictReader(open("original_study/has_test_frameworks.csv")))
print(f"{'Number of test files >= 1':30} {len(tested):>16}")  