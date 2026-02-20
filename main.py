from __future__ import annotations

import pickle
from collections import UserDict
from datetime import date, datetime, timedelta


class Field:
    def __init__(self, value: str):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value: str):
        self._validate(value)
        super().__init__(value)

    @staticmethod
    def _validate(value: str) -> None:
        if not isinstance(value, str):
            raise ValueError("Phone number must be a string.")
        if not value.isdigit() or len(value) != 10:
            raise ValueError("Phone number must contain exactly 10 digits.")


class Birthday(Field):
    def __init__(self, value: str):
        try:
            birthday_date = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError as error:
            raise ValueError("Invalid date format. Use DD.MM.YYYY") from error
        super().__init__(birthday_date)

    def __str__(self) -> str:
        return self.value.strftime("%d.%m.%Y")


class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: list[Phone] = []
        self.birthday: Birthday | None = None

    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    def remove_phone(self, phone: str) -> bool:
        phone_obj = self.find_phone(phone)
        if phone_obj is None:
            return False
        self.phones.remove(phone_obj)
        return True

    def edit_phone(self, old_phone: str, new_phone: str) -> bool:
        phone_obj = self.find_phone(old_phone)
        if phone_obj is None:
            return False
        phone_obj.value = Phone(new_phone).value
        return True

    def find_phone(self, phone: str) -> Phone | None:
        for phone_obj in self.phones:
            if phone_obj.value == phone:
                return phone_obj
        return None

    def add_birthday(self, birthday: str) -> None:
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        phones = "; ".join(phone.value for phone in self.phones) if self.phones else "-"
        birthday = str(self.birthday) if self.birthday else "-"
        return f"Contact name: {self.name.value}, phones: {phones}, birthday: {birthday}"


class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Record | None:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        self.data.pop(name, None)

    def get_upcoming_birthdays(self) -> list[dict[str, str]]:
        today = date.today()
        end_date = today + timedelta(days=7)
        upcoming_birthdays: list[dict[str, str]] = []

        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday = record.birthday.value
            current_year_birthday = birthday.replace(year=today.year)

            if current_year_birthday < today:
                current_year_birthday = current_year_birthday.replace(year=today.year + 1)

            if today <= current_year_birthday <= end_date:
                congratulation_date = current_year_birthday
                if congratulation_date.weekday() == 5:
                    congratulation_date += timedelta(days=2)
                elif congratulation_date.weekday() == 6:
                    congratulation_date += timedelta(days=1)

                upcoming_birthdays.append(
                    {
                        "name": record.name.value,
                        "congratulation_date": congratulation_date.strftime("%d.%m.%Y"),
                    }
                )

        return sorted(
            upcoming_birthdays,
            key=lambda item: datetime.strptime(item["congratulation_date"], "%d.%m.%Y").date(),
        )


def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyError as error:
            return error.args[0] if error.args else "Contact not found."
        except ValueError as error:
            return error.args[0] if error.args else "Invalid input."
        except IndexError as error:
            return error.args[0] if error.args else "Not enough arguments."

    return inner


@input_error
def add_contact(args: list[str], book: AddressBook) -> str:
    if len(args) < 2:
        raise ValueError("Give me name and phone please.")
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."

    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."

    record.add_phone(phone)
    return message


@input_error
def change_contact(args: list[str], book: AddressBook) -> str:
    if len(args) < 3:
        raise ValueError("Give me name, old phone and new phone please.")
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError("Contact not found.")
    if not record.edit_phone(old_phone, new_phone):
        raise ValueError("Old phone number not found.")
    return "Contact updated."


@input_error
def show_phone(args: list[str], book: AddressBook) -> str:
    if len(args) < 1:
        raise ValueError("Enter user name.")
    name, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError("Contact not found.")
    if not record.phones:
        return "No phones found for this contact."
    return "; ".join(phone.value for phone in record.phones)


@input_error
def show_all(_: list[str], book: AddressBook) -> str:
    if not book.data:
        return "No contacts saved."
    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args: list[str], book: AddressBook) -> str:
    if len(args) < 2:
        raise ValueError("Give me name and birthday please.")
    name, birthday, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError("Contact not found.")
    record.add_birthday(birthday)
    return "Birthday added."


@input_error
def show_birthday(args: list[str], book: AddressBook) -> str:
    if len(args) < 1:
        raise ValueError("Enter user name.")
    name, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError("Contact not found.")
    if record.birthday is None:
        return "Birthday is not set for this contact."
    return str(record.birthday)


@input_error
def birthdays(_: list[str], book: AddressBook) -> str:
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next 7 days."
    return "\n".join(f"{item['name']}: {item['congratulation_date']}" for item in upcoming)


def parse_input(user_input: str) -> tuple[str, list[str]]:
    cmd, *args = user_input.strip().split()
    return cmd.lower(), args


def save_data(book: AddressBook, filename: str = "addressbook.pkl") -> None:
    with open(filename, "wb") as file:
        pickle.dump(book, file)


def load_data(filename: str = "addressbook.pkl") -> AddressBook:
    try:
        with open(filename, "rb") as file:
            book = pickle.load(file)
            if isinstance(book, AddressBook):
                return book
    except (FileNotFoundError, EOFError, pickle.UnpicklingError):
        pass
    return AddressBook()


def main() -> None:
    book = load_data()
    print("Welcome to the assistant bot!")

    try:
        while True:
            user_input = input("Enter a command: ")

            if not user_input.strip():
                print("Enter a command.")
                continue

            command, args = parse_input(user_input)

            if command in ["close", "exit"]:
                print("Good bye!")
                break
            if command == "hello":
                print("How can I help you?")
            elif command == "add":
                print(add_contact(args, book))
            elif command == "change":
                print(change_contact(args, book))
            elif command == "phone":
                print(show_phone(args, book))
            elif command == "all":
                print(show_all(args, book))
            elif command == "add-birthday":
                print(add_birthday(args, book))
            elif command == "show-birthday":
                print(show_birthday(args, book))
            elif command == "birthdays":
                print(birthdays(args, book))
            else:
                print("Invalid command.")
    finally:
        save_data(book)


if __name__ == "__main__":
    main()
