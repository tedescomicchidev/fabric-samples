// The workbench's own table (Rayfin data model): one row per action on an exception.
// Exceptions themselves are read from the TrackTraceUX semantic model; this table stores what people did about them.
// Place this file where the project's data service expects entities (see rayfin/rayfin.yml, services.data.path),
// and register it as the template's instructions describe.
import { entity, role, uuid, text, set, date } from '@microsoft/rayfin-core';

@entity()
@role('authenticated', '*')
export class ExceptionAction {
  @uuid() id!: string;

  // Which exception: "MISMATCH|<line_id>|<yyyy-mm-dd>", "REJECTION|<submission_id>" or "DELAY|<shipment_id>".
  @text({ max: 120 }) exception_key!: string;

  @set('assign', 'root_cause', 'note', 'close') action!: 'assign' | 'root_cause' | 'note' | 'close';

  @text({ optional: true, max: 200 }) assignee?: string;

  // For root_cause, one of: SCANNER_FAULT, BYPASS_MODE, OPERATOR_ERROR, DATA_SUBMISSION, CARRIER_DELAY, OTHER.
  @text({ optional: true, max: 40 }) root_cause?: string;

  @text({ optional: true, max: 2000 }) note?: string;

  // File name of an attachment in the app's file storage, for example the maintenance log.
  @text({ optional: true, max: 260 }) attachment?: string;

  @text({ max: 255 }) user_id!: string; // claims.sub of the signed-in user

  @text({ max: 200 }) user_name!: string;

  @date() created_at!: Date;
}
