import { fetchWithBearer } from '../../lib/authenticatedFetch.js';

const resources = {
  dashboard: 'overview', borrowers: 'borrowers', applications: 'applications',
  approvals: 'approvals', offers: 'offers', loans: 'loans', repayments: 'repayments',
  payments: 'payments', mpesa: 'mpesa', ledger: 'ledger', pricing: 'products',
  risk: 'risk', kyc: 'kyc', reports: 'reports', support: 'support',
  notifications: 'notifications', staff: 'staff', settings: 'settings', audit: 'audit',
};

export const adminColumns = {
  borrowers: [['Borrower', 'full_name'], ['Phone', 'mpesa_phone'], ['Account', 'account_reference'], ['Status', 'account_status'], ['Joined', 'created_at']],
  applications: [['Application', 'application_reference'], ['Applicant', 'full_name'], ['Amount', 'requested_amount'], ['Submitted', 'submitted_at'], ['Status', 'status']],
  approvals: [['Application', 'application_reference'], ['Applicant', 'full_name'], ['Amount', 'requested_amount'], ['Submitted', 'submitted_at'], ['Status', 'status']],
  offers: [['Application', 'application_reference'], ['Borrower', 'full_name'], ['Principal', 'principal'], ['Expires', 'expires_at'], ['Status', 'offer_status']],
  loans: [['Loan', 'loan_reference'], ['Borrower', 'full_name'], ['Principal', 'principal'], ['Outstanding principal', 'outstanding_principal'], ['Status', 'status']],
  repayments: [['Due date', 'due_date'], ['Loan', 'loan_reference'], ['Borrower', 'full_name'], ['Amount due', 'amount_due'], ['Status', 'status']],
  payments: [['Reference', 'provider_transaction_reference'], ['Type', 'payment_type'], ['Loan', 'loan_reference'], ['Amount', 'amount'], ['Status', 'status']],
  mpesa: [['Reference', 'external_reference'], ['Phone', 'mpesa_phone'], ['Type', 'request_type'], ['Amount', 'amount'], ['Status', 'status']],
  ledger: [['Journal', 'transaction_reference'], ['Account', 'ledger_account_reference'], ['Debit', 'debit_amount'], ['Credit', 'credit_amount'], ['Posted', 'posted_at']],
  pricing: [['Product', 'name'], ['Minimum', 'minimum_amount'], ['Maximum', 'maximum_amount'], ['Pricing rules', 'pricing_rule_count'], ['Status', 'status']],
  risk: [['Signal', 'signal_type'], ['Entity', 'entity'], ['Reference', 'resource_reference'], ['Severity', 'severity'], ['Created', 'created_at']],
  kyc: [['Applicant', 'full_name'], ['Account', 'account_reference'], ['ID verified', 'national_id_verified'], ['Phone verified', 'phone_verified'], ['Last reviewed', 'last_reviewed_at']],
  support: [['Ticket', 'id'], ['Customer', 'full_name'], ['Subject', 'subject'], ['Category', 'category'], ['Status', 'status']],
  notifications: [['Type', 'notification_type'], ['Channel', 'channel'], ['Audience', 'full_name'], ['Delivery', 'delivery_status'], ['Scheduled', 'scheduled_at']],
  staff: [['Staff', 'staff_reference'], ['Email', 'email'], ['Role', 'admin_role'], ['Last active', 'last_login_at'], ['Active', 'is_active']],
  audit: [['Timestamp', 'created_at'], ['Actor', 'actor'], ['Action', 'action'], ['Resource', 'resource'], ['Details', 'details']],
};

export async function getAdminView(page, { signal, search = '', offset = 0 } = {}) {
  const resource = resources[page];
  if (!resource) throw new Error('Unknown dashboard view.');
  const params = new URLSearchParams();
  if (!['dashboard', 'reports', 'settings'].includes(page)) {
    params.set('limit', '50');
    params.set('offset', String(offset));
  }
  if (search && ['borrowers', 'applications', 'approvals', 'loans'].includes(page)) params.set('q', search);
  const query = params.toString();
  const response = await fetchWithBearer('/api/v1/admin/' + resource + (query ? '?' + query : ''),
    { signal }, { fetchRequest: globalThis.fetch });
  if (response.status === 401 || response.status === 403) throw new Error('A staff session is required to view this data.');
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('The admin data service is unavailable.');
  }
  const result = await response.json();
  if (!Object.prototype.hasOwnProperty.call(result, 'data')) throw new Error('The admin data response is unavailable.');
  return { data: result.data, meta: result.meta || {} };
}
