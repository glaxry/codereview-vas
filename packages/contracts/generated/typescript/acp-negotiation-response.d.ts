/* Generated from acp-negotiation-response.v1.json; do not edit. */

/**
 * @minItems 1
 * @maxItems 16
 */
export type Capabilities =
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
 * This interface was referenced by `AcpNegotiationResponse`'s JSON-Schema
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
export type SelectedVersion = string;
export type ServerName = string;

export interface AcpNegotiationResponse {
  capabilities: Capabilities;
  selected_version: SelectedVersion;
  server_name: ServerName;
}
