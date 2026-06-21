/* Generated from event-cursor.v1.json; do not edit. */

/**
 * This interface was referenced by `EventCursor`'s JSON-Schema
 * via the `definition` "EventId".
 */
export type EventId = string;
export type Sequence = number;

export interface EventCursor {
  event_id: EventId;
  sequence: Sequence;
}
