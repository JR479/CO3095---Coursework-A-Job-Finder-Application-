# CO3095 Job Finder Application

A text-based job finder application written in Python

## Team
- rs865
- jr479
- yxay1
- ag709


## Project structure
- `main.py`: the text menus
- `jobfinder/accounts.py`: Section 1 (US01 to US09)
- `jobfinder/search.py`: Section 2 (US10 to US18)
- `jobfinder/applications.py`: Section 3 (US19 to US27)
- `jobfinder/vacancies.py`: Section 4 (US28 to US36)
- `jobfinder/data.json`: the text file that everything is saved in (it comes with sample data)
- `<student id>/test/blackbox/<technique>/`: black-box test cases, one folder per team member
- `<student id>/test/whitebox/<technique>/`: white-box test cases (including symbolic execution and concolic testing)

## How to uncompress the zip and import project:

1. Extract the ZIP to a folder you can write to. Right-click the ZIP and choose **Extract Here** in the Charles Wilson labs or **Extract All** on Windows.
2. In PyCharm, choose **File > Open**. Open the folder that contains `main.py`, `jobfinder` and this README.
3. Select Python 3.12 or 3.13. If PyCharm asks for an interpreter, you can create a local virtual environment.

Python already includes everything needed to run the app and its unit tests. Coverage needs a separate install.

## How to run the application:

Python code does not have to be compiled first.

Right-click `main.py` and choose **Run 'main'**. To run it from a terminal instead, open the folder containing `main.py` and enter the command below. Use `python` in place of `python3` if that's how you normally start Python.

    python3 main.py

Type a menu number and press Enter. All four sample accounts use the password `Leicester1`.

| Role | Email addresses |
| --- | --- |
| Job seeker | `sam@example.com`, `priya@example.com` |
| Recruiter | `rita@example.com`, `omar@example.com` |

### Why the date stays the same

The sample clock starts on 14 December 2026. Three wrong passwords lock the account for 15 minutes on that clock. Waiting 15 minutes in real time won't unlock it. To move time forward or switch to real time, choose **5** on the main menu. Option **3** in Accounts lets you reset the password.

### Restore the sample data

Run one copy of Job Finder at a time. The app reads and saves changes in `jobfinder/data.json`. To start again, close the app and extract just that file from the ZIP. This will replace your saved changes.

## Run the search tests

In PyCharm, right-click a test file or folder and choose **Run 'Python tests in ...'**. For the terminal commands below, start in the folder containing `main.py`.

### One test file

    python3 -m unittest ag709/test/blackbox/equivalence_partitioning/test_us10_ep.py

### One technique

    python3 -m unittest discover -s ag709/test/blackbox/equivalence_partitioning -t .

Change the folder after `-s` to try another technique. Each test file names the tools it uses.

| Folder under `ag709/test` | Techniques |
| --- | --- |
| `blackbox` | `equivalence_partitioning`, `boundary_value_analysis`, `category_partition`, `random_testing` |
| `whitebox` | `statement_testing`, `branch_testing`, `condition_testing`, `loop_testing`, `mutation_testing`, `symbolic_execution`, `concolic_testing` |

## Checking coverage

In a Linux lab terminal, run these commands to set up coverage. If your virtual environment is already active, just run the last line.

    python3 -m venv .venv
    source .venv/bin/activate
    python3 -m pip install coverage

For example, these two commands show which branches the equivalence partitioning tests reach.

    coverage run --branch -m unittest discover -s ag709/test/blackbox/equivalence_partitioning -t .
    coverage report -m

Leave out `--branch` for statement coverage alone. If the shell can't find `coverage`, use `python3 -m coverage` in its place.
