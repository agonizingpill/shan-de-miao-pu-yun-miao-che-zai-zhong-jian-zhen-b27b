        import {workspace} from '../workspace.js';
        import {request} from '../api.js';
        import {el} from '../dom.js';
        import {dataView, status} from '../widgets.js';

        const page = {
  "title": "减振垫批验收与应付",
  "module": "减振垫验收",
  "caption": "减振垫验收单",
  "detail": "按同路线同架型已复核读数，装前装后各拟合振动随载重变化；重叠段预测降幅处处达到一成方可验收，通过后记应付。",
  "path": "/pad_orders",
  "columns": [
    {"name": "code", "label": "验收单号"},
    {"name": "supplier", "label": "供应商"},
    {"name": "batch", "label": "减振垫批次"},
    {"name": "route", "label": "场内路线"},
    {"name": "rack_type", "label": "架型"},
    {"name": "stage", "label": "验收状态"},
    {"name": "min_reduction", "label": "最低降幅"},
    {"name": "overlap_span", "label": "重叠载重区间 kg"},
    {"name": "before_count", "label": "装前读数"},
    {"name": "after_count", "label": "装后读数"},
    {"name": "payable_state", "label": "应付状态"},
    {"name": "reversal_note", "label": "冲账说明"}
  ],
  "layout": "split",
  "view": "table",
  "actions": [
    {
      "name": "submit_order",
      "label": "提交批次验收",
      "path": "/pad_orders/submit",
      "fields": [
        {"name": "code", "label": "验收单号", "kind": "text", "initial": "PAD-ORDER-QA"},
        {"name": "supplier", "label": "供应商", "kind": "text", "initial": "岭雨苗木运输合作社"},
        {"name": "batch", "label": "减振垫批次", "kind": "text", "initial": "PAD-BATCH-02"},
        {"name": "route", "label": "场内路线", "kind": "text", "initial": "EAST-REEF"},
        {"name": "rack_type", "label": "架型", "kind": "text", "initial": "横抽盘架"},
        {"name": "before", "label": "装前读数（逗号分隔）", "kind": "list", "initial": "PAD-B11,PAD-B12,PAD-B13"},
        {"name": "after", "label": "装后读数（逗号分隔）", "kind": "list", "initial": "PAD-A11,PAD-A12,PAD-A13"}
      ],
      "help": "提交时只检查读数同路线、同架型、已复核；验收时才判定降幅。",
      "roles": ["operator", "reviewer"],
      "success": "已提交"
    },
    {
      "name": "accept_order",
      "label": "验收通过并记应付",
      "path": "/pad_orders/accept",
      "fields": [
        {"name": "order", "label": "验收单号", "kind": "text", "initial": "PAD-ORDER-QA"}
      ],
      "help": "两条单争用同一读数时，先通过验收者取得，另一单验收被拒。",
      "roles": ["reviewer"],
      "success": "已验收"
    }
  ]
};

        export const {title} = page;
        export const key = "pad_orders";

        async function purchasePanel(root) {
          const rows = await request('/pad_orders/purchase');
          const columns = [
            {"name": "code", "label": "验收单号"},
            {"name": "supplier", "label": "供应商"},
            {"name": "batch", "label": "减振垫批次"},
            {"name": "min_reduction", "label": "最低降幅"},
            {"name": "payable_state", "label": "应付状态"},
            {"name": "reversal_note", "label": "冲账说明"}
          ];
          const panel = el('section', {class:'ledger', 'aria-label':'采购应付视图'},
            el('h2',{},'采购应付视图'), dataView(rows, columns, 'table'));
          root.querySelector('.ledger')?.before(panel);
        }

        export async function render(root, role) {
          await workspace(root, role, page);
          try {
            await purchasePanel(root);
          } catch (error) {
            root.append(status(error.message, 'error'));
          }
        }
