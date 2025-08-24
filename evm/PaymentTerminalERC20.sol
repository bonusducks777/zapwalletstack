// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract PaymentTerminalERC20 is ReentrancyGuard {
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
        address requestedTokenContract; // address(0) for native token
    }

    address public owner;
    Transaction public activeTransaction;
    Transaction[] public recentTransactions;
    uint256 public txCounter;
    uint8 public constant MAX_RECENT_TX = 10;

    event NewActiveTransaction(uint256 id, uint256 amount, string description, string merchantName, string merchantLocation, string itemizedList, address requestedTokenContract);
    event PaymentReceived(uint256 id, address payer, uint256 amount, address tokenContract);
    event TransactionCancelled(uint256 id);
    event FundsWithdrawn(address to, uint256 amount, address tokenContract);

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
        string calldata itemizedList,
        address requestedTokenContract // address(0) for native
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
            itemizedList: itemizedList,
            requestedTokenContract: requestedTokenContract
        });
        emit NewActiveTransaction(txCounter, amount, description, merchantName, merchantLocation, itemizedList, requestedTokenContract);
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
        if (activeTransaction.requestedTokenContract == address(0)) {
            // Native token
            require(msg.value == activeTransaction.amount, "Incorrect amount");
        } else {
            // ERC20
            require(msg.value == 0, "Do not send native token");
            IERC20 token = IERC20(activeTransaction.requestedTokenContract);
            require(token.allowance(msg.sender, address(this)) >= activeTransaction.amount, "Insufficient allowance");
            require(token.transferFrom(msg.sender, address(this), activeTransaction.amount), "ERC20 transfer failed");
        }
        activeTransaction.paid = true;
        activeTransaction.payer = msg.sender;
        _pushRecent(activeTransaction);
        emit PaymentReceived(activeTransaction.id, msg.sender, activeTransaction.amount, activeTransaction.requestedTokenContract);
    }

    function clearActiveTransaction() external onlyOwner {
        require(activeTransaction.id != 0, "No active tx");
        require(activeTransaction.paid || activeTransaction.cancelled, "Tx not finished");
        delete activeTransaction;
    }

    function getContractBalance(address tokenContract) external view returns (uint256) {
        if (tokenContract == address(0)) {
            return address(this).balance;
        } else {
            return IERC20(tokenContract).balanceOf(address(this));
        }
    }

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
        string memory itemizedList,
        address requestedTokenContract
    ) {
        Transaction memory t = activeTransaction;
        return (t.id, t.amount, t.payer, t.paid, t.timestamp, t.description, t.cancelled, t.merchantName, t.merchantLocation, t.itemizedList, t.requestedTokenContract);
    }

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
        string[] memory itemizedLists,
        address[] memory requestedTokenContracts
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
        requestedTokenContracts = new address[](len);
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
            requestedTokenContracts[i] = t.requestedTokenContract;
        }
    }

    function getRecentTransactionsCount() external view returns (uint256) {
        return recentTransactions.length;
    }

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
        string memory itemizedList,
        address requestedTokenContract
    ) {
        require(index < recentTransactions.length, "Index out of bounds");
        Transaction memory t = recentTransactions[index];
        return (t.id, t.amount, t.payer, t.paid, t.timestamp, t.description, t.cancelled, t.merchantName, t.merchantLocation, t.itemizedList, t.requestedTokenContract);
    }

    function getPaymentStatus() external view returns (bool paid, address payer, bool cancelled, address requestedTokenContract) {
        return (activeTransaction.paid, activeTransaction.payer, activeTransaction.cancelled, activeTransaction.requestedTokenContract);
    }

    function withdraw(address payable to, address tokenContract) external onlyOwner nonReentrant {
        if (tokenContract == address(0)) {
            uint256 bal = address(this).balance;
            require(bal > 0, "No funds");
            (bool sent, ) = to.call{value: bal}("");
            require(sent, "Withdraw failed");
            emit FundsWithdrawn(to, bal, tokenContract);
        } else {
            IERC20 token = IERC20(tokenContract);
            uint256 bal = token.balanceOf(address(this));
            require(bal > 0, "No funds");
            require(token.transfer(to, bal), "ERC20 withdraw failed");
            emit FundsWithdrawn(to, bal, tokenContract);
        }
    }

    function _pushRecent(Transaction memory t) internal {
        recentTransactions.push(t);
        if (recentTransactions.length > MAX_RECENT_TX) {
            for (uint i = 0; i < recentTransactions.length - MAX_RECENT_TX; i++) {
                recentTransactions[i] = recentTransactions[i + 1];
            }
            recentTransactions.pop();
        }
    }

    receive() external payable {}
    fallback() external payable {}
}
