def main():
    while True:
        print("\n=== Job Finder ===")
        print("1. Accounts and profiles   (Section 1)")
        print("2. Search and discovery    (Section 2)")
        print("3. Shortlisting and applying (Section 3)")
        print("4. Employers and vacancies (Section 4)")
        print("0. Quit")
        choice = input("Choose an option: ").strip()

        if choice == "0":
            print("Goodbye.")
            break
        elif choice in ("1", "2", "3", "4"):
            print("Not built yet.")
        else:
            print("Invalid option, please try again.")


if __name__ == "__main__":
    main()