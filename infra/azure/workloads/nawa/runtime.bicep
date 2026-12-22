param location string
param tags object
param workloadName string
param releaseId string
param environmentResourceName string
param evidenceStorageName string
param runtimeIdentityId string
param migrationIdentityId string
param registryLoginServer string
param keyVaultUri string
param runtimeDatabaseSecretName string
param runtimeDatabaseSecretVersion string
param oidcSecretName string
param oidcSecretVersion string
param migrationDatabaseSecretName string
param migrationDatabaseSecretVersion string
param apiImage string
param webImage string
param workerImage string
param webOrigin string
param oidcIssuer string
param oidcClientId string
param enableApplication bool = false

resource hosting 'Microsoft.App/managedEnvironments@2025-07-01' existing = {
  name: environmentResourceName
}

resource application 'Microsoft.App/containerApps@2025-07-01' = if (enableApplication) {
  name: workloadName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${runtimeIdentityId}': {}
    }
  }
  properties: {
    environmentId: hosting.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false
        allowInsecure: false
        targetPort: 8080
        transport: 'http'
      }
      registries: [
        {
          server: registryLoginServer
          identity: runtimeIdentityId
        }
      ]
      secrets: [
        {
          name: 'nawa-database-url'
          keyVaultUrl: '${keyVaultUri}secrets/${runtimeDatabaseSecretName}/${runtimeDatabaseSecretVersion}'
          identity: runtimeIdentityId
        }
        {
          name: 'nawa-oidc-client-secret'
          keyVaultUrl: '${keyVaultUri}secrets/${oidcSecretName}/${oidcSecretVersion}'
          identity: runtimeIdentityId
        }
      ]
    }
    template: {
      revisionSuffix: releaseId
      terminationGracePeriodSeconds: 30
      scale: {
        minReplicas: 1
        maxReplicas: 1
      }
      volumes: [
        {
          name: 'evidence'
          storageType: 'AzureFile'
          storageName: evidenceStorageName
          mountOptions: 'uid=10001,gid=10001,dir_mode=0770,file_mode=0660'
        }
      ]
      containers: [
        {
          name: 'api'
          image: apiImage
          command: [
            'python'
            '-m'
            'uvicorn'
            'uae_ai.main:app'
            '--host'
            '0.0.0.0'
            '--port'
            '8000'
          ]
          env: [
            {
              name: 'APP_ENV'
              value: 'production'
            }
            {
              name: 'AUTH_MODE'
              value: 'oidc'
            }
            {
              name: 'SEED_DEMO'
              value: 'false'
            }
            {
              name: 'MODEL_MODE'
              value: 'extractive'
            }
            {
              name: 'RETRIEVAL_MODE'
              value: 'lexical'
            }
            {
              name: 'INLINE_INGESTION'
              value: 'false'
            }
            {
              name: 'DATA_DIR'
              value: '/app/.data'
            }
            {
              name: 'OCR_MODE'
              value: 'auto'
            }
            {
              name: 'OCR_LANGUAGES'
              value: 'eng+ara'
            }
            {
              name: 'OCR_MAX_PAGES'
              value: '6'
            }
            {
              name: 'NAWA_RECOVERY_QUARANTINE'
              value: 'false'
            }
            {
              name: 'WEB_ORIGIN'
              value: webOrigin
            }
            {
              name: 'OIDC_ISSUER'
              value: oidcIssuer
            }
            {
              name: 'OIDC_CLIENT_ID'
              value: oidcClientId
            }
            {
              name: 'OIDC_REDIRECT_URI'
              value: '${webOrigin}/auth/callback'
            }
            {
              name: 'DATABASE_URL'
              secretRef: 'nawa-database-url'
            }
            {
              name: 'OIDC_CLIENT_SECRET'
              secretRef: 'nawa-oidc-client-secret'
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/health/ready'
                port: 8000
                scheme: 'HTTP'
              }
              periodSeconds: 30
              failureThreshold: 10
              timeoutSeconds: 2
              initialDelaySeconds: 30
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/health/live'
                port: 8000
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/health/ready'
                port: 8000
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
          ]
          volumeMounts: [
            {
              volumeName: 'evidence'
              mountPath: '/app/.data'
            }
          ]
        }
        {
          name: 'web'
          image: webImage
          command: [
            'nginx'
            '-g'
            'daemon off;'
          ]
          env: []
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/health/ready'
                port: 8080
                scheme: 'HTTP'
              }
              periodSeconds: 30
              failureThreshold: 10
              timeoutSeconds: 2
              initialDelaySeconds: 30
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/health/live'
                port: 8080
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/health/ready'
                port: 8080
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
          ]
          volumeMounts: []
        }
        {
          name: 'worker'
          image: workerImage
          command: [
            'python'
            '/opt/nawa-worker-supervisor.py'
          ]
          env: [
            {
              name: 'APP_ENV'
              value: 'production'
            }
            {
              name: 'AUTH_MODE'
              value: 'oidc'
            }
            {
              name: 'SEED_DEMO'
              value: 'false'
            }
            {
              name: 'MODEL_MODE'
              value: 'extractive'
            }
            {
              name: 'RETRIEVAL_MODE'
              value: 'lexical'
            }
            {
              name: 'INLINE_INGESTION'
              value: 'false'
            }
            {
              name: 'DATA_DIR'
              value: '/app/.data'
            }
            {
              name: 'OCR_MODE'
              value: 'auto'
            }
            {
              name: 'OCR_LANGUAGES'
              value: 'eng+ara'
            }
            {
              name: 'OCR_MAX_PAGES'
              value: '6'
            }
            {
              name: 'NAWA_RECOVERY_QUARANTINE'
              value: 'false'
            }
            {
              name: 'WEB_ORIGIN'
              value: webOrigin
            }
            {
              name: 'OIDC_ISSUER'
              value: oidcIssuer
            }
            {
              name: 'OIDC_CLIENT_ID'
              value: oidcClientId
            }
            {
              name: 'OIDC_REDIRECT_URI'
              value: '${webOrigin}/auth/callback'
            }
            {
              name: 'DATABASE_URL'
              secretRef: 'nawa-database-url'
            }
            {
              name: 'WORKER_HEARTBEAT_FILE'
              value: '/tmp/nawa-worker-heartbeat'
            }
          ]
          resources: {
            cpu: 1
            memory: '2Gi'
          }
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/health/ready'
                port: 8001
                scheme: 'HTTP'
              }
              periodSeconds: 40
              failureThreshold: 8
              timeoutSeconds: 2
              initialDelaySeconds: 40
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/health/live'
                port: 8001
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/health/ready'
                port: 8001
                scheme: 'HTTP'
              }
              periodSeconds: 10
              failureThreshold: 3
              timeoutSeconds: 2
            }
          ]
          volumeMounts: [
            {
              volumeName: 'evidence'
              mountPath: '/app/.data'
            }
          ]
        }
      ]
    }
  }
}

resource migration 'Microsoft.App/jobs@2025-07-01' = {
  name: '${workloadName}-migrate'
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${migrationIdentityId}': {}
    }
  }
  properties: {
    environmentId: hosting.id
    workloadProfileName: 'Consumption'
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 600
      replicaRetryLimit: 0
      manualTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
      }
      registries: [
        {
          server: registryLoginServer
          identity: migrationIdentityId
        }
      ]
      secrets: [
        {
          name: 'nawa-migration-database-url'
          keyVaultUrl: '${keyVaultUri}secrets/${migrationDatabaseSecretName}/${migrationDatabaseSecretVersion}'
          identity: migrationIdentityId
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'migrate'
          image: apiImage
          command: [
            'python'
            '-m'
            'alembic'
            'upgrade'
            'head'
          ]
          env: [
            {
              name: 'DATABASE_URL'
              secretRef: 'nawa-migration-database-url'
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
        }
      ]
    }
  }
}

output migrationJobId string = migration.id
output applicationCreationEnabled bool = enableApplication
