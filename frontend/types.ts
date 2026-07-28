export type PageView = 
  | 'landing' 
  | 'login' 
  | 'register' 
  | 'workspace' 
  | 'chat' 
  | 'settings' 
  | 'profile' 
  | 'admin' 
  | 'analytics' 
  | 'data' 
  | 'square' 
  | 'dev'
  | 'forbidden';

export type AdminTab = 'agents' | 'knowledge' | 'observability' | 'enterprise';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  modelUsed?: string;
  tokensUsed?: number;
  thinkingSteps?: string[];
  groundingSources?: { title: string; url: string }[];
}

export interface ChatSession {
  id: string;
  title: string;
  updatedAt: string;
  messagesCount: number;
  tags: string[];
  messages: ChatMessage[];
  systemInstruction?: string;
  model: string;
  temperature: number;
  topP: number;
}

export interface ModelConfig {
  model: string;
  temperature: number;
  topP: number;
  topK: number;
  maxOutputTokens: number;
  systemInstruction: string;
  thinkingLevel: 'LOW' | 'HIGH' | 'MINIMAL';
  searchGrounding: boolean;
  decisionMode: 'Standard' | 'Deep Reasoner' | 'Multi-Agent Consensus';
}

export interface Agent {
  id: string;
  name: string;
  category: 'Finance' | 'Gaming' | 'Sentiment' | 'Academic' | 'Catering' | 'Custom';
  status: 'Active' | 'Idle' | 'Training' | 'Disabled';
  efficiency: string;
  description: string;
  iconName: string;
  emoji: string;
  author: string;
  deployments: number;
  rating: number;
  version: string;
  systemPrompt: string;
  tools: string[];
  memoryEnabled: boolean;
}

export interface DecisionTask {
  id: string;
  title: string;
  category: string;
  priority: 'High' | 'Medium' | 'Low';
  status: 'Completed' | 'In Progress' | 'Queued' | 'Review Required';
  confidenceScore: number;
  assignedAgent: string;
  createdAt: string;
  updatedAt: string;
  summary: string;
  keyOutputs: string[];
}

export interface ReportItem {
  id: string;
  title: string;
  type: 'Executive Brief' | 'Risk Audit' | 'Strategic Opportunity' | 'Operational Forecast';
  date: string;
  author: string;
  format: 'PDF' | 'Markdown' | 'Interactive Dashboard';
  size: string;
  summary: string;
  sections: { heading: string; body: string }[];
}

export interface DataSource {
  id: string;
  name: string;
  type: 'SQLite' | 'PostgreSQL' | 'DuckDB' | 'Snowflake' | 'REST API' | 'Google Sheets' | 'CSV Cluster' | 'VectorDB';
  status: 'Connected' | 'Syncing' | 'Disrupted';
  recordsCount: string;
  lastSync: string;
  healthScore: number;
}

export interface ExecutionLog {
  id: string;
  timestamp: string;
  agentName: string;
  action: string;
  latencyMs: number;
  tokens: number;
  costEstimate: string;
  status: 'SUCCESS' | 'WARN' | 'ERROR';
  details: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  type: 'Structured' | 'Unstructured' | 'Semantic Layer';
  vectorSize: string;
  documentsCount: number;
  lastUpdated: string;
  status: 'Active' | 'Indexing';
}

export interface MemoryItem {
  id: string;
  category: 'User Preference' | 'Domain Fact' | 'Workflow Constraint' | 'Entity Mapping';
  key: string;
  value: string;
  confidence: number;
  createdAt: string;
}

export interface UserProfile {
  name: string;
  email: string;
  role: string;
  organization: string;
  tier: 'Enterprise Precision' | 'Pro Architect' | 'Free Individual';
  apiKeyCount: number;
  memoryEntries: number;
}

export interface SystemSettings {
  language: 'en-US' | 'zh-CN' | 'ja-JP' | 'de-DE';
  theme: 'Swiss Monochrome' | 'High Contrast Light' | 'Studio Dark';
  defaultModel: string;
  defaultTemperature: number;
  safetyThreshold: 'Strict' | 'Standard' | 'Permissive';
  enableMemory: boolean;
  enableTelemetry: boolean;
  webhookUrl: string;
  customApiKey: string;
}
