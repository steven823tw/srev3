export interface FAQItem {
  question: string;
  answer: string;
  category: string;
}

export const FAQ_CATEGORIES = [
  {
    name: '日常运维',
    questions: [
      { question: '如何查看服务器状态？', answer: '前往“资源管理”页面，可以查看所有资产的实时状态。支持按类型（虚拟机/物理机/存储）筛选。' },
      { question: '如何执行远程命令？', answer: '目前支持通过剧本引擎执行预定义的操作。在“剧本编排”页面选择相应的剧本并执行。' },
    ]
  },
  {
    name: '告警处理',
    questions: [
      { question: '如何处理告警？', answer: '在“告警中心”页面可以查看所有告警。点击告警卡片可查看详情，支持确认和解决操作。' },
      { question: '告警级别如何划分？', answer: 'P0 - 严重（立即处理）、P1 - 高优（15分钟内）、P2 - 中优（1小时内）、P3 - 低优（24小时内）、P4 - 信息。' },
    ]
  },
  {
    name: '变更管理',
    questions: [
      { question: '如何发起变更？', answer: '在“工单看板”页面点击“新建工单”，填写变更内容后提交审批。' },
      { question: '如何迁移虚拟机？', answer: '在“迁移管理”页面填写虚拟机ID、源主机和目标主机，点击“运行完整迁移”执行8阶段迁移流程。' },
    ]
  },
  {
    name: '平台管理',
    questions: [
      { question: '如何接入新平台？', answer: '在“平台管理”页面点击“注册平台”，填写平台信息（名称、类型、地址、凭证）后保存。支持 vSphere、KVM、FusionSphere 等平台。' },
      { question: '如何同步资产？', answer: '在“平台管理”页面选择平台后点击“同步”按钮，系统将自动从平台拉取最新资产数据。' },
    ]
  }
];
