// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "./PaymentTerminal.sol";

contract PaymentTerminalFactory {
    address[] public deployedTerminals;

    event TerminalDeployed(address indexed terminal, address indexed owner);

    function createTerminal() external returns (address) {
        PaymentTerminal terminal = new PaymentTerminal(msg.sender);
        deployedTerminals.push(address(terminal));
        emit TerminalDeployed(address(terminal), msg.sender);
        return address(terminal);
    }

    function getDeployedTerminals() external view returns (address[] memory) {
        return deployedTerminals;
    }
}
