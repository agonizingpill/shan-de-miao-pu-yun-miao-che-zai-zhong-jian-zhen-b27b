        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "减振垫试装读数",
  "module": "减振垫试验",
  "caption": "减振垫试装读数",
  "detail": "同路线同架型记录装前、装后试车振动，经复核后才能作为验收依据。撤回读数会退回待验收单、作废已验收单。",
  "path": "/pad_readings",
  "columns": [
    {"name": "code", "label": "读数编号"},
    {"name": "route", "label": "场内路线"},
    {"name": "rack_type", "label": "架型"},
    {"name": "stage", "label": "试装阶段"},
    {"name": "load_kg", "label": "载重 kg"},
    {"name": "rms", "label": "台架 RMS"},
    {"name": "sensor_ref", "label": "试车记录号"},
    {"name": "verified", "label": "已复核"},
    {"name": "withdrawn", "label": "已撤回"},
    {"name": "accepted_order", "label": "供验收单"}
  ],
  "layout": "split",
  "view": "table",
  "actions": [
    {
      "name": "record_reading",
      "label": "登记试装读数",
      "path": "/pad_readings/record",
      "fields": [
        {"name": "code", "label": "读数编号", "kind": "text", "initial": "PAD-QA"},
        {"name": "route", "label": "场内路线", "kind": "text", "initial": "EAST-REEF"},
        {"name": "rack_type", "label": "架型", "kind": "text", "initial": "横抽盘架"},
        {"name": "stage", "label": "试装阶段（装前/装后）", "kind": "text", "initial": "装前"},
        {"name": "load_kg", "label": "载重 kg", "kind": "float", "initial": 90},
        {"name": "rms", "label": "台架 RMS", "kind": "float", "initial": 0.91},
        {"name": "sensor_ref", "label": "试车记录号", "kind": "text", "initial": "SENS-PAD-QA"}
      ],
      "help": "RMS 只来自内部仿真台架，装前装后须同路线同架型。",
      "roles": ["operator", "reviewer"],
      "success": "已写入"
    },
    {
      "name": "verify_reading",
      "label": "复核试装读数",
      "path": "/pad_readings/verify",
      "fields": [
        {"name": "reading", "label": "读数编号", "kind": "text", "initial": "PAD-QA"}
      ],
      "help": "核对传感器号与载重后进入验收依据。",
      "roles": ["reviewer"],
      "success": "已复核"
    },
    {
      "name": "withdraw_reading",
      "label": "撤回减振垫读数",
      "path": "/pad_readings/withdraw",
      "fields": [
        {"name": "reading", "label": "读数编号", "kind": "text", "initial": "PAD-QA"}
      ],
      "help": "待验收单退回；已验收单作废并冲回应付，重试不重复冲账。",
      "roles": ["reviewer"],
      "success": "已撤回"
    }
  ]
};

        export const {title} = page;
        export const key = "pad_readings";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
