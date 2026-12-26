// Slack -> SRE Agent. Every minute this Logic App reads new messages of one channel and sends those that start with "!aiops"
// to the "slack-question" HTTP trigger. The agent answers in the same Slack thread.
// After deployment: 1) sign in to the "slack-aiops-inbound" API connection in the Azure portal, 2) enable the Logic App.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param agentName string = 'sre-aiops-demo'
@description('Slack channel ID, the same one that deploy_agent.py got with --slack-channel.')
param slackChannel string
@description('triggerUrl of the slack-question HTTP trigger.')
param triggerUrl string
@minLength(1)
@description('Slack user IDs that may ask. Required: a message starts an agent run.')
param allowedUsers array
@allowed([ 'Enabled', 'Disabled' ])
param state string = 'Disabled'

var tags = { purpose: 'aiops-sre-agent-test' }

#disable-next-line BCP081
resource agent 'Microsoft.App/agents@2026-11-01-preview' existing = { name: agentName }

resource slack 'Microsoft.Web/connections@2016-06-01' = {
  name: 'slack-aiops-inbound'
  location: location
  tags: tags
  properties: { displayName: 'Slack (AIOps inbound)', api: { id: subscriptionResourceId('Microsoft.Web/locations/managedApis', location, 'slack') } }
}

resource flow 'Microsoft.Logic/workflows@2019-05-01' = {
  name: 'logic-aiops-slack-inbound'
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {
    state: state
    parameters: { '$connections': { value: { slack: { connectionId: slack.id, connectionName: slack.name, id: slack.properties.api.id } } } }
    definition: {
      '$schema': 'https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#'
      contentVersion: '1.0.0.0'
      parameters: { '$connections': { type: 'Object', defaultValue: {} } }
      triggers: { every_minute: { type: 'Recurrence', recurrence: { frequency: 'Minute', interval: 1 } } }
      actions: {
        // Each run reads the minute before its scheduled time, so no message is read twice or skipped.
        window_end: { type: 'Compose', runAfter: {}, inputs: '@div(sub(ticks(formatDateTime(trigger()[\'scheduledTime\'], \'yyyy-MM-ddTHH:mm:00Z\')), ticks(\'1970-01-01T00:00:00Z\')), 10000000)' }
        read_channel: {
          type: 'ApiConnection'
          runAfter: { window_end: [ 'Succeeded' ] }
          inputs: {
            host: { connection: { name: '@parameters(\'$connections\')[\'slack\'][\'connectionId\']' } }
            method: 'get'
            path: '/conversations.history'
            queries: { channel: slackChannel, oldest: '@{sub(outputs(\'window_end\'), 60)}', latest: '@{outputs(\'window_end\')}', limit: 50 }
          }
        }
        questions: {
          type: 'Query'
          runAfter: { read_channel: [ 'Succeeded' ] }
          inputs: {
            from: '@coalesce(body(\'read_channel\')?[\'value\'], json(\'[]\'))'
            where: '@and(startsWith(toLower(coalesce(item()?[\'text\'], \'\')), \'!aiops\'), empty(coalesce(item()?[\'bot_id\'], \'\')), ${empty(allowedUsers) ? 'true' : 'contains(json(\'${string(allowedUsers)}\'), item()?[\'user\'])'})'
          }
        }
        each_question: {
          type: 'Foreach'
          runAfter: { questions: [ 'Succeeded' ] }
          foreach: '@body(\'questions\')'
          actions: {
            ask_agent: {
              type: 'Http'
              inputs: {
                method: 'POST'
                uri: triggerUrl
                authentication: { type: 'ManagedServiceIdentity', audience: 'https://azuresre.dev' }
                body: { text: '@{trim(substring(item()?[\'text\'], 6))}', thread_ts: '@{item()?[\'ts\']}', user: '@{item()?[\'user\']}' }
              }
            }
          }
        }
      }
    }
  }
}

// SRE Agent Standard User: may start runs, may not change the agent.
resource caller 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(agent.id, flow.id, 'standard-user')
  scope: agent
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2d84a65a-63b2-4343-bbb6-31105d857bc1')
    principalId: flow.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

output logicAppName string = flow.name
output connectionName string = slack.name
