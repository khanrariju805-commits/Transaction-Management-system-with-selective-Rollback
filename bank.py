from copy import deepcopy
from datetime import date, datetime
import math


class TransactionManagementSystem:
    def __init__(self, minimum_balance=250, daily_limit=100000):
        self.minimum_balance = float(minimum_balance)
        self.daily_limit = float(daily_limit)
        self.accounts = {}
        self.transactions =[]
        self.rejected = []
        self.next_id = 1

    def create_account(self, account, balance):
        account = str(account).strip()
        try:
            opening_balance = float(balance)
        except (TypeError, ValueError):
            print("Invalid opening balance.")
            return
        if not math.isfinite(opening_balance):
            print("Invalid opening balance.")
            return
        if not account or account in self.accounts:
            print("Invalid or existing account number.")
        elif opening_balance < self.minimum_balance:
            print("Opening balance is below the minimum balance.")
        else:
            self.accounts[account] = {
                "opening": opening_balance,
                "balance": opening_balance,
            }
            print("Account created successfully.")

    def reject(self, operation, reason):
        self.rejected.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "operation": operation,
            "reason": reason,
        })
        print("Transaction rejected:", reason)

    def replay(self, transactions):
        state = deepcopy(self.accounts)
        daily_totals = {}
        for account_data in state.values():
            account_data["balance"] = account_data["opening"]

        for item in transactions:
            kind = item["type"]
            amount = item["amount"]
            source = item.get("from")
            destination = item.get("to")
            account =item.get("account")
            day = item["date"]

            if not math.isfinite(amount) or amount <= 0:
                return None, "Amount must be greater than zero."

            if kind == "DEPOSIT":
                if account not in state:
                    return None, "Account does not exist."
                state[account]["balance"] += amount
                continue

            if kind not in ("WITHDRAW", "TRANSFER"):
                return None, "Invalid transaction type."

            if source not in state:
                return None, "Source account does not exist."

            if kind == "TRANSFER":
                if destination not in state:
                    return None, "Destination account does not exist."
                if source == destination:
                    return None, "Source and destination must differ."

            key = (source, day)
            total = daily_totals.get(key, 0.0) + amount
            if total > self.daily_limit:
                return None, "Daily withdrawal limit exceeded."

            if state[source]["balance"] - amount < self.minimum_balance:
                return None, "Minimum balance requirement violated."

            if kind == "WITHDRAW":
                state[source]["balance"] -= amount
            else:
                state[source]["balance"] -= amount
                state[destination]["balance"] += amount

            daily_totals[key] = total

        return state, None

    def add_transaction(self, kind, amount, account=None, source=None, destination=None):
        account = account.strip() if isinstance(account, str) else account
        source = source.strip() if isinstance(source, str) else source
        destination = destination.strip() if isinstance(destination, str) else destination

        try:
            numeric_amount = float(amount)
        except (TypeError, ValueError):
            self.reject(kind, "Amount must be greater than zero.")
            return

        item = {
            "id": f"T{self.next_id}",
            "type": kind,
            "amount": numeric_amount,
            "date": date.today().isoformat(),
            "time": datetime.now().strftime("%H:%M:%S"),
            "account": account,
            "from": source,
            "to": destination,
        }

        if not math.isfinite(numeric_amount) or numeric_amount <= 0:
            self.reject(kind, "Amount must be greater than zero.")
            return

        proposed = self.transactions + [item]
        state, error = self.replay(proposed)
        if error:
            self.reject(kind, error)
            return

        self.accounts = state
        self.transactions = proposed
        self.next_id += 1
        print("Transaction successful. ID:", item["id"])

    def deposit(self, account, amount):
        self.add_transaction("DEPOSIT", amount, account=account)

    def withdraw(self, account, amount):
        self.add_transaction("WITHDRAW", amount, source=account)

    def transfer(self, source, destination, amount):
        self.add_transaction("TRANSFER", amount, source=source, destination=destination)

    def rollback(self, transaction_id):
        target_id = str(transaction_id).strip().lower()
        index = next(
            (i for i, item in enumerate(self.transactions) if item["id"].lower() == target_id),
            None,
        )
        if index is None:
            self.reject("ROLLBACK", "Transaction not found.")
            return

        selected = self.transactions[index]
        proposed = self.transactions[:index] + self.transactions[index + 1 :]
        state, error = self.replay(proposed)

        if error:
            self.reject("ROLLBACK", f"Cannot cancel {selected['id']}: {error}")
            print("Original balances and history remain unchanged.")
            return

        self.accounts = state
        self.transactions = proposed
        self.rejected.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "operation": "ROLLBACK",
            "reason": f"{selected['id']} cancelled successfully.",
        })
        print("Rollback successful.")

    def undo_last(self):
        if self.transactions:
            self.rollback(self.transactions[-1]["id"])
        else:
            print("No transaction available to undo.")

    def show_balances(self):
        print("\nACCOUNT BALANCES")
        for account, data in self.accounts.items():
            print(f"{account}: Rs. {data['balance']:.2f}")

    def show_transactions(self):
        print("\nSUCCESSFUL TRANSACTIONS")
        for item in self.transactions:
            print(item)
        if not self.transactions:
            print("No successful transactions.")

    def show_rejected(self):
        print("\nREJECTED TRANSACTIONS")
        for item in self.rejected:
            print(item)
        if not self.rejected:
            print("No rejected transactions.")

    @staticmethod
    def affected_accounts(item):
        if item["type"] == "DEPOSIT":
            return {item["account"]}
        if item["type"] == "WITHDRAW":
            return {item["from"]}
        if item["type"] == "TRANSFER":
            return {item["from"], item["to"]}
        return set()

    def show_dependencies(self):
        print("\nTRANSACTION DEPENDENCIES")
        found = False
        for i, earlier in enumerate(self.transactions):
            for later in self.transactions[i + 1 :]:
                common = self.affected_accounts(earlier) & self.affected_accounts(later)
                if common:
                    found = True
                    print(
                        f"{later['id']} may depend on {earlier['id']}: "
                        f"{', '.join(sorted(common))}"
                    )
        if not found:
            print("No possible dependencies found.")


def read_amount(message):
    try:
        amount = float(input(message))
        if not math.isfinite(amount) or amount <= 0:
            print("Amount must be greater than zero.")
            return None
        return amount
    except ValueError:
        print("Enter a valid number.")
        return None


def main():
    bank = TransactionManagementSystem()
    bank.create_account("A", 10000)
    bank.create_account("B", 2000)
    bank.create_account("C", 1000)

    while True:
        print("\nTRANSACTION MANAGEMENT SYSTEM")
        print("1. Create Account")
        print("2. Deposit")
        print("3. Withdraw")
        print("4. Transfer")
        print("5. Undo Latest Transaction")
        print("6. Selective Rollback")
        print("7. Account Balances")
        print("8. Successful Transaction History")
        print("9. Rejected Transaction History")
        print("10. Transaction Dependencies")
        print("0. Exit")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            account = input("Account number: ").strip()
            amount = read_amount("Opening balance: ")
            if amount is not None:
                bank.create_account(account, amount)
        elif choice == "2":
            account = input("Account number: ").strip()
            amount = read_amount("Deposit amount: ")
            if amount is not None:
                bank.deposit(account, amount)
        elif choice == "3":
            account = input("Account number: ").strip()
            amount = read_amount("Withdrawal amount: ")
            if amount is not None:
                bank.withdraw(account, amount)
        elif choice == "4":
            source = input("Sender account: ").strip()
            destination = input("Receiver account: ").strip()
            amount = read_amount("Transfer amount: ")
            if amount is not None:
                bank.transfer(source, destination, amount)
        elif choice == "5":
            bank.undo_last()
        elif choice == "6":
            bank.rollback(input("Transaction ID: ").strip())
        elif choice == "7":
            bank.show_balances()
        elif choice == "8":
            bank.show_transactions()
        elif choice == "9":
            bank.show_rejected()
        elif choice == "10":
            bank.show_dependencies()
        elif choice == "0":
            print("Thank you for using the system.")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()