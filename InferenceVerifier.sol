// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract InferenceVerifier {
    address public owner;
    uint256 public constant MIN_STAKE = 0.01 ether;

    mapping(address => uint256) public nodeStakes;
    mapping(bytes32 => bool) public attested;

    event NodeStaked(address indexed node, uint256 totalStake);
    event NodeSlashed(address indexed node, uint256 slashedAmount, address indexed challenger);
    event ReceiptVerified(bytes32 indexed receiptHash, address indexed signer);

    constructor() {
        owner = msg.sender;
    }

    // Economic bond: nodes lock collateral before serving verifiable inference
    function registerAndStake() external payable {
        require(msg.value >= MIN_STAKE, "insufficient stake");
        nodeStakes[msg.sender] += msg.value;
        emit NodeStaked(msg.sender, nodeStakes[msg.sender]);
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

    // Game-theoretic penalty: slash malicious node bond and reward challenger
    function slashInvalidNode(address maliciousNode, bytes32 fraudulentReceipt) external {
        require(msg.sender == owner, "only protocol governance");
        uint256 penalty = nodeStakes[maliciousNode];
        require(penalty > 0, "no active stake");

        nodeStakes[maliciousNode] = 0;
        attested[fraudulentReceipt] = false;
        payable(msg.sender).transfer(penalty);

        emit NodeSlashed(maliciousNode, penalty, msg.sender);
    }
}