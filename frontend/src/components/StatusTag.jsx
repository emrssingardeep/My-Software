import React from 'react'
import { Badge, HStack, Icon, Spinner, Text } from '@chakra-ui/react'
import { Clock, CheckCircle2, UserCheck, Globe } from 'lucide-react'
import { STATUS_SCHEMES, STATUS_LABELS } from '../theme.js'

const ICONS = {
  pending: Clock,
  ai_graded: CheckCircle2,
  teacher_reviewed: UserCheck,
  published: Globe,
}

export default function StatusTag({ status, size = 'sm' }) {
  const scheme = STATUS_SCHEMES[status] || 'gray'
  const label = STATUS_LABELS[status] || status || 'unknown'
  const IconComp = ICONS[status]
  return (
    <Badge colorScheme={scheme} fontSize={size === 'sm' ? 'xs' : 'sm'} px={2} py={0.5} borderRadius="full">
      <HStack spacing={1}>
        {status === 'pending' ? (
          <Spinner size="xs" />
        ) : IconComp ? (
          <Icon as={IconComp} boxSize={3} />
        ) : null}
        <Text as="span">{label}</Text>
      </HStack>
    </Badge>
  )
}
