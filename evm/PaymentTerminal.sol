// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;


import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

contract PaymentTerminal is ReentrancyGuard {
    // Returns all fields of the active transaction as a tuple for frontend compatibility

    function getActiveTransactionFields() external view returns (
        uint256 id,
        uint256 amount,
        address payer,
        bool paid,
        uint256 timestamp,
        string memory description,
        bool cancelled,
        string memory merchantName,
        string memory merchantLocation,
        string memory itemizedList
    ) {
        Transaction memory t = activeTransaction;
        return (t.id, t.amount, t.payer, t.paid, t.timestamp, t.description, t.cancelled, t.merchantName, t.merchantLocation, t.itemizedList);
    }

    struct Transaction {
        uint256 id;
        uint256 amount;
        address payer;
        bool paid;
        uint256 timestamp;
        string description;
        bool cancelled;
        string merchantName;
        string merchantLocation;
        string itemizedList;
    }

    address public owner;
    Transaction public activeTransaction;
    Transaction[] public recentTransactions;
    uint256 public txCounter;
    uint8 public constant MAX_RECENT_TX = 10;

    event NewActiveTransaction(uint256 id, uint256 amount, string description, string merchantName, string merchantLocation, string itemizedList);
    event PaymentReceived(uint256 id, address payer, uint256 amount);
    event TransactionCancelled(uint256 id);
    event FundsWithdrawn(address to, uint256 amount);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    constructor(address _owner) {
        owner = _owner;
    }

    function setActiveTransaction(
        uint256 amount,
        string calldata description,
        string calldata merchantName,
        string calldata merchantLocation,
        string calldata itemizedList
    ) external onlyOwner {
        require(
            activeTransaction.id == 0 || activeTransaction.paid || activeTransaction.cancelled,
            "Finish or cancel current tx first"
        );
        require(amount > 0, "Amount must be > 0");
        txCounter++;
        activeTransaction = Transaction({
            id: txCounter,
            amount: amount,
            payer: address(0),
            paid: false,
            timestamp: block.timestamp,
            description: description,
            cancelled: false,
            merchantName: merchantName,
            merchantLocation: merchantLocation,
            itemizedList: itemizedList
        });
        emit NewActiveTransaction(txCounter, amount, description, merchantName, merchantLocation, itemizedList);
    }

    function cancelActiveTransaction() external onlyOwner {
        require(activeTransaction.id != 0, "No active tx");
        require(!activeTransaction.paid, "Already paid");
        require(!activeTransaction.cancelled, "Already cancelled");
        activeTransaction.cancelled = true;
        _pushRecent(activeTransaction);
        emit TransactionCancelled(activeTransaction.id);
        delete activeTransaction;
    }

    function payActiveTransaction() external payable nonReentrant {
        require(activeTransaction.id != 0, "No active tx");
        require(!activeTransaction.paid, "Already paid");
        require(!activeTransaction.cancelled, "Tx cancelled");
        require(msg.value == activeTransaction.amount, "Incorrect amount");
        activeTransaction.paid = true;
        activeTransaction.payer = msg.sender;
        _pushRecent(activeTransaction);
        emit PaymentReceived(activeTransaction.id, msg.sender, msg.value);
    }
    // Owner can clear the active transaction after payment (to allow new tx)
    function clearActiveTransaction() external onlyOwner {
        require(activeTransaction.id != 0, "No active tx");
        require(activeTransaction.paid || activeTransaction.cancelled, "Tx not finished");
        delete activeTransaction;
    }
    // Returns the contract's current balance
    function getContractBalance() external view returns (uint256) {
        return address(this).balance;
    }
    // Returns all recent transactions as tuples (for frontend)
    function getAllRecentTransactions() external view returns (
        uint256[] memory ids,
        uint256[] memory amounts,
        address[] memory payers,
        bool[] memory paids,
        uint256[] memory timestamps,
        string[] memory descriptions,
        bool[] memory cancelleds,
        string[] memory merchantNames,
        string[] memory merchantLocations,
        string[] memory itemizedLists
    ) {
        uint256 len = recentTransactions.length;
        ids = new uint256[](len);
        amounts = new uint256[](len);
        payers = new address[](len);
        paids = new bool[](len);
        timestamps = new uint256[](len);
        descriptions = new string[](len);
        cancelleds = new bool[](len);
        merchantNames = new string[](len);
        merchantLocations = new string[](len);
        itemizedLists = new string[](len);
        for (uint256 i = 0; i < len; i++) {
            Transaction memory t = recentTransactions[i];
            ids[i] = t.id;
            amounts[i] = t.amount;
            payers[i] = t.payer;
            paids[i] = t.paid;
            timestamps[i] = t.timestamp;
            descriptions[i] = t.description;
            cancelleds[i] = t.cancelled;
            merchantNames[i] = t.merchantName;
            merchantLocations[i] = t.merchantLocation;
            itemizedLists[i] = t.itemizedList;
        }
    }
    // Internal: push to recentTransactions and trim if needed
    function _pushRecent(Transaction memory t) internal {
        recentTransactions.push(t);
        if (recentTransactions.length > MAX_RECENT_TX) {
            for (uint i = 0; i < recentTransactions.length - MAX_RECENT_TX; i++) {
                recentTransactions[i] = recentTransactions[i + 1];
            }
            recentTransactions.pop();
        }
    }

    function withdraw(address payable to) external onlyOwner nonReentrant {
        uint256 bal = address(this).balance;
        require(bal > 0, "No funds");
        (bool sent, ) = to.call{value: bal}("");
        require(sent, "Withdraw failed");
        emit FundsWithdrawn(to, bal);
    }


    // Returns the number of recent transactions
    function getRecentTransactionsCount() external view returns (uint256) {
        return recentTransactions.length;
    }

    // Returns a single recent transaction as a tuple
    function getRecentTransactionFields(uint256 index) external view returns (
        uint256 id,
        uint256 amount,
        address payer,
        bool paid,
        uint256 timestamp,
        string memory description,
        bool cancelled,
        string memory merchantName,
        string memory merchantLocation,
        string memory itemizedList
    ) {
        require(index < recentTransactions.length, "Index out of bounds");
        Transaction memory t = recentTransactions[index];
        return (t.id, t.amount, t.payer, t.paid, t.timestamp, t.description, t.cancelled, t.merchantName, t.merchantLocation, t.itemizedList);
    }

    function getPaymentStatus() external view returns (bool paid, address payer, bool cancelled) {
        return (activeTransaction.paid, activeTransaction.payer, activeTransaction.cancelled);
    }

    receive() external payable {}
    fallback() external payable {}
}
