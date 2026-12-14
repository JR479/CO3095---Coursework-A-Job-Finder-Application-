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

Copy the .zip file.

Right-click the zip and choose Extract All (Extract Here on the lab computers). Extract it to a folder you can write to.
Start PyCharm.

Choose File > Open, select the extracted project folder, and click OK.

If PyCharm says that no Python interpreter is configured, click the link in that message and add a new local interpreter. A new virtual environment inside the project folder is fine.

## How to run the application:

Right-click `main.py` and choose Run 'main'. The menus appear in the Run window at the bottom. Type the number of an option and press Enter.

It can also be started from the Terminal tab:

    python3 main.py

Sample accounts (the password for all of them is `Leicester1`):
- sam@example.com and priya@example.com are job seekers
- rita@example.com and omar@example.com are recruiters

The sample data is set up for 14 December 2026, so the application uses that as today's date. Option 5 on the main menu changes the date or switches to the real date. The fixed time does not move on by itself, so an account that is locked for 15 minutes after three wrong passwords stays locked until option 5 is used to set a later time.

Everything is saved to `jobfinder/data.json`. To go back to the sample data, extract that file from the zip again.
