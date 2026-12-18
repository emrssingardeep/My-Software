import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link as RouterLink } from 'react-router-dom'
import {
  Badge,
  Box,
  Flex,
  Heading,
  HStack,
  Icon,
  Link,
  SimpleGrid,
  Stat,
  StatLabel,
  StatNumber,
  Table,
  Tbody,
  Td,
  Text,
  Th,
  Thead,
  Tr,
} from '@chakra-ui/react'
import {
  Users,
  School,
  FileCheck2,
  Settings as SettingsIcon,
  HeartPulse,
  Activity,
} from 'lucide-react'
import api from '../../lib/api.js'
import PageShell, { Loading, ErrorAlert } from '../../components/PageShell.jsx'

function StatCard({ icon: IconComp, label, value, color }) {
  return (
    <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
      <HStack spacing={3}>
        <Flex
          w={10}
          h={10}
          rounded="md"
          bg={`${color}.500`}
          color="white"
          align="center"
          justify="center"
        >
          <Icon as={IconComp} boxSize={5} />
        </Flex>
        <Stat>
          <StatLabel color="gray.500" fontSize="xs">
            {label}
          </StatLabel>
          <StatNumber>{value}</StatNumber>
        </Stat>
      </HStack>
    </Box>
  )
}

function HealthDot({ ok }) {
  return (
    <Box
      w={3}
      h={3}
      rounded="full"
      bg={ok ? 'green.400' : 'red.400'}
      display="inline-block"
    />
  )
}

export default function AdminDashboard() {
  const statsQ = useQuery({
    queryKey: ['admin-stats'],
    queryFn: async () => (await api.get('/admin/stats')).data,
  })

  const aiModeQ = useQuery({
    queryKey: ['admin-ai-mode'],
    queryFn: async () => (await api.get('/admin/ai-mode')).data,
  })

  const healthQ = useQuery({
    queryKey: ['admin-health'],
    queryFn: async () => (await api.get('/admin/health')).data,
    refetchInterval: 30000,
  })

  const auditQ = useQuery({
    queryKey: ['admin-audit-log'],
    queryFn: async () =>
      (await api.get('/admin/audit-log', { params: { limit: 10 } })).data,
  })

  const stats = statsQ.data || {}
  const health = healthQ.data || {}

  const services = Object.entries(health).filter(
    ([k]) => typeof health[k] === 'object' || typeof health[k] === 'boolean'
  )

  const auditItems = Array.isArray(auditQ.data?.items)
    ? auditQ.data.items
    : Array.isArray(auditQ.data)
    ? auditQ.data
    : []

  return (
    <PageShell
      help={{
        title: 'Admin dashboard',
        text:
          'System-wide statistics and health. Manage accounts from the Users page and configure grading from Settings.',
      }}
    >
      <PageShell.Header
        title="System overview"
        subtitle="High-level health of your English Lab deployment."
      />

      {statsQ.isLoading ? (
        <Loading />
      ) : statsQ.error ? (
        <ErrorAlert error={statsQ.error} title="Could not load stats" />
      ) : (
        <SimpleGrid columns={{ base: 1, sm: 2, lg: 4 }} spacing={3}>
          <StatCard
            icon={Users}
            label="Total users"
            value={stats.total_users ?? stats.users ?? 0}
            color="blue"
          />
          <StatCard
            icon={School}
            label="Classes"
            value={stats.total_classes ?? stats.classes ?? 0}
            color="green"
          />
          <StatCard
            icon={FileCheck2}
            label="Submissions today"
            value={stats.submissions_today ?? 0}
            color="orange"
          />
          <StatCard
            icon={Activity}
            label="Total submissions"
            value={stats.total_submissions ?? 0}
            color="purple"
          />
        </SimpleGrid>
      )}

      <SimpleGrid columns={{ base: 1, lg: 2 }} spacing={4}>
        <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
          <Flex align="center" justify="space-between" mb={3}>
            <HStack>
              <Icon as={HeartPulse} boxSize={5} color="red.400" />
              <Heading size="sm">System health</Heading>
            </HStack>
            <Text fontSize="xs" color="gray.500">
              Refreshes every 30s
            </Text>
          </Flex>
          {healthQ.isLoading ? (
            <Loading />
          ) : healthQ.error ? (
            <ErrorAlert error={healthQ.error} title="Could not load health" />
          ) : (
            <Table size="sm" variant="simple">
              <Thead>
                <Tr>
                  <Th>Service</Th>
                  <Th>Status</Th>
                </Tr>
              </Thead>
              <Tbody>
                {services.length === 0 ? (
                  <Tr>
                    <Td colSpan={2} color="gray.500" fontSize="sm">
                      No services reported.
                    </Td>
                  </Tr>
                ) : (
                  services.map(([key, val]) => {
                    const ok =
                      val === true ||
                      val === 'ok' ||
                      val === 'up' ||
                      val?.status === 'ok' ||
                      val?.status === 'up' ||
                      val?.healthy === true
                    const detail =
                      typeof val === 'object' ? val?.status || val?.message || '' : ''
                    return (
                      <Tr key={key}>
                        <Td textTransform="capitalize">{key.replace(/_/g, ' ')}</Td>
                        <Td>
                          <HStack>
                            <HealthDot ok={ok} />
                            <Text fontSize="xs" color={ok ? 'green.700' : 'red.700'}>
                              {ok ? 'Healthy' : 'Down'}
                            </Text>
                            {detail ? (
                              <Text fontSize="xs" color="gray.500">
                                {String(detail)}
                              </Text>
                            ) : null}
                          </HStack>
                        </Td>
                      </Tr>
                    )
                  })
                )}
              </Tbody>
            </Table>
          )}
        </Box>

        <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
          <Flex align="center" justify="space-between" mb={3}>
            <HStack>
              <Icon as={SettingsIcon} boxSize={5} color="gray.500" />
              <Heading size="sm">Grading engine</Heading>
            </HStack>
            <Link as={RouterLink} to="/admin/settings" fontSize="xs" color="blue.600">
              Configure
            </Link>
          </Flex>
          <Text fontSize="sm" color="gray.700">
            Current AI mode:{' '}
            <Badge colorScheme="blue" textTransform="uppercase">
              {aiModeQ.data?.mode || '-'}
            </Badge>
          </Text>
          {aiModeQ.data?.has_api_key === false ? (
            <Text fontSize="xs" color="orange.600" mt={2}>
              Warning: no AI API key configured.
            </Text>
          ) : null}
        </Box>
      </SimpleGrid>

      <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
        <Heading size="sm" mb={3}>
          Recent audit log
        </Heading>
        {auditQ.isLoading ? (
          <Loading />
        ) : auditQ.error ? (
          <ErrorAlert error={auditQ.error} title="Could not load audit log" />
        ) : auditItems.length === 0 ? (
          <Text fontSize="sm" color="gray.500">
            No audit events.
          </Text>
        ) : (
          <Table size="sm">
            <Thead>
              <Tr>
                <Th>When</Th>
                <Th>Actor</Th>
                <Th>Action</Th>
                <Th>Target</Th>
              </Tr>
            </Thead>
            <Tbody>
              {auditItems.slice(0, 10).map((a, i) => (
                <Tr key={a.id || i}>
                  <Td color="gray.500" fontSize="xs">
                    {a.created_at || a.timestamp
                      ? new Date(a.created_at || a.timestamp).toLocaleString()
                      : ''}
                  </Td>
                  <Td fontSize="sm">{a.actor || a.username || a.user_id || '-'}</Td>
                  <Td fontSize="sm">{a.action || a.event || '-'}</Td>
                  <Td fontSize="sm" color="gray.600">
                    {a.target || a.resource || ''}
                  </Td>
                </Tr>
              ))}
            </Tbody>
          </Table>
        )}
      </Box>
    </PageShell>
  )
}
