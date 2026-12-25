// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract InferenceVerifier {
    address public owner;
    uint256 public constant MIN_STAKE = 0.01 ether;
    uint256 public constant WITHDRAW_DELAY = 1 days;

    mapping(address => uint256) public nodeStakes;
    mapping(address => uint256) public withdrawUnlockTime;
    mapping(bytes32 => bool) public attested;

    event NodeStaked(address indexed node, uint256 totalStake);
    event WithdrawRequested(address indexed node, uint256 unlockTime);
    event NodeWithdrawn(address indexed node, uint256 amount);
    event NodeSlashed(address indexed node, uint256 slashedAmount, address indexed challenger);
    event ReceiptVerified(bytes32 indexed receiptHash, address indexed signer);

    constructor() {
        owner = msg.sender;
    }

    function registerAndStake() external payable {
        require(msg.value >= MIN_STAKE, "insufficient stake");
        withdrawUnlockTime[msg.sender] = 0; // cancel pending exit on restake
        nodeStakes[msg.sender] += msg.value;
        emit NodeStaked(msg.sender, nodeStakes[msg.sender]);
    }

    function requestWithdraw() external {
        require(nodeStakes[msg.sender] > 0, "no active stake");
        withdrawUnlockTime[msg.sender] = block.timestamp + WITHDRAW_DELAY;
        emit WithdrawRequested(msg.sender, withdrawUnlockTime[msg.sender]);
    }

    function withdraw() external {
        uint256 amount = nodeStakes[msg.sender];
        uint256 unlock = withdrawUnlockTime[msg.sender];
        require(amount > 0, "no active stake");
        require(unlock > 0 && block.timestamp >= unlock, "withdraw timelock active");

        nodeStakes[msg.sender] = 0;
        withdrawUnlockTime[msg.sender] = 0;
        (bool sent, ) = payable(msg.sender).call{value: amount}("");
        require(sent, "ETH transfer failed");

        emit NodeWithdrawn(msg.sender, amount);
    }

    function verifyReceipt(
        bytes32 modelHash,
        bytes32 inputHash,
        bytes32 outputHash,
        bytes calldata sig
    ) external returns (address signer) {
        bytes32 receiptHash = sha256(abi.encodePacked(modelHash, inputHash, outputHash));
        bytes32 ethSigned = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", receiptHash));
        require(sig.length == 65, "invalid sig length");

        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v < 27) v += 27;
        signer = ecrecover(ethSigned, v, r, s);
        require(nodeStakes[signer] >= MIN_STAKE, "node below min stake");

        attested[receiptHash] = true;
        emit ReceiptVerified(receiptHash, signer);
    }

    function slashInvalidNode(address maliciousNode, bytes32 fraudulentReceipt) external {
        require(msg.sender == owner, "only protocol governance");
        uint256 penalty = nodeStakes[maliciousNode];
        require(penalty > 0, "no active stake");

        nodeStakes[maliciousNode] = 0;
        withdrawUnlockTime[maliciousNode] = 0;
        attested[fraudulentReceipt] = false;
        (bool sent, ) = payable(msg.sender).call{value: penalty}("");
        require(sent, "ETH transfer failed");

        emit NodeSlashed(maliciousNode, penalty, msg.sender);
    }
}