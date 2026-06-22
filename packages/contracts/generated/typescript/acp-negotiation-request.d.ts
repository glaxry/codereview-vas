/* Generated from acp-negotiation-request.v1.json; do not edit. */

export type ClientName = string;
/**
 * @minItems 1
 * @maxItems 16
 */
export type RequestedCapabilities =
  | [AcpCapability]
  | [AcpCapability, AcpCapability]
  | [AcpCapability, AcpCapability, AcpCapability]
  | [AcpCapability, AcpCapability, AcpCapability, AcpCapability]
  | [AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability]
  | [AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability]
  | [AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability, AcpCapability]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ]
  | [
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability,
      AcpCapability
    ];
/**
 * This interface was referenced by `AcpNegotiationRequest`'s JSON-Schema
 * via the `definition` "AcpCapability".
 */
export type AcpCapability =
  | "task_create"
  | "issue_location"
  | "candidate_diff"
  | "verification_progress"
  | "approval"
  | "reconnect"
  | "local_snapshot";
/**
 * @minItems 1
 * @maxItems 8
 */
export type SupportedVersions =
  | [string]
  | [string, string]
  | [string, string, string]
  | [string, string, string, string]
  | [string, string, string, string, string]
  | [string, string, string, string, string, string]
  | [string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string];

export interface AcpNegotiationRequest {
  client_name: ClientName;
  requested_capabilities: RequestedCapabilities;
  supported_versions: SupportedVersions;
}
