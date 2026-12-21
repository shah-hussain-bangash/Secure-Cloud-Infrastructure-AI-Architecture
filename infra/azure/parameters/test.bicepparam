using '../main.bicep'

// Compilation fixture, not an approved deployment parameter set.
param environmentName = 'test'
param ownerReference = 'REVIEW-ONLY-NO-OWNER-ASSIGNED'
param logRetentionDays = 30
param logDailyQuotaGb = 1
