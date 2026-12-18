import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  Box,
  Flex,
  HStack,
  Icon,
  Text,
  VStack,
  useColorModeValue,
} from '@chakra-ui/react'
import {
  LayoutDashboard,
  BookOpen,
  Trophy,
  Award,
  GraduationCap,
  Users,
  Settings,
  Upload,
  FileText,
  Grid3x3,
  School,
} from 'lucide-react'

const NAV = {
  student: [
    { to: '/student/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/student/exercises', label: 'Exercises', icon: BookOpen },
    { to: '/student/grades', label: 'Grades', icon: Trophy },
    { to: '/student/badges', label: 'Badges', icon: Award },
  ],
  teacher: [
    { to: '/teacher/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/teacher/exercises', label: 'Exercises', icon: FileText },
    { to: '/teacher/grid', label: 'Class Grid', icon: Grid3x3 },
    { to: '/teacher/bulk-upload', label: 'Bulk Upload', icon: Upload },
  ],
  admin: [
    { to: '/admin/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/admin/users', label: 'Users', icon: Users },
    { to: '/admin/settings', label: 'Settings', icon: Settings },
  ],
}

function NavItem({ to, label, icon: IconComp }) {
  const activeBg = useColorModeValue('blue.50', 'blue.900')
  const activeColor = useColorModeValue('blue.700', 'blue.200')
  const hoverBg = useColorModeValue('gray.50', 'gray.700')
  return (
    <NavLink to={to} style={{ textDecoration: 'none' }}>
      {({ isActive }) => (
        <HStack
          px={3}
          py={2}
          rounded="md"
          bg={isActive ? activeBg : 'transparent'}
          color={isActive ? activeColor : 'gray.700'}
          _hover={{ bg: isActive ? activeBg : hoverBg }}
          fontWeight="medium"
          fontSize="sm"
          spacing={2}
        >
          <Icon as={IconComp} boxSize={4} />
          <Text>{label}</Text>
        </HStack>
      )}
    </NavLink>
  )
}

export default function Sidebar({ role }) {
  const items = NAV[role] || []
  const RoleIcon =
    role === 'teacher' ? School : role === 'admin' ? Settings : GraduationCap

  return (
    <Box
      as="aside"
      w={{ base: 0, md: 60 }}
      display={{ base: 'none', md: 'flex' }}
      flexDirection="column"
      bg="white"
      borderRightWidth="1px"
      borderColor="gray.200"
      flexShrink={0}
      minH="100vh"
    >
      <Flex h={16} align="center" gap={2} px={5} borderBottomWidth="1px" borderColor="gray.200">
        <Flex
          h={8}
          w={8}
          rounded="md"
          bg="blue.500"
          color="white"
          align="center"
          justify="center"
        >
          <Icon as={RoleIcon} boxSize={5} />
        </Flex>
        <Text fontWeight="semibold">English Lab</Text>
      </Flex>
      <VStack as="nav" align="stretch" spacing={1} p={3} flex={1}>
        {items.map((item) => (
          <NavItem key={item.to} {...item} />
        ))}
      </VStack>
      <Box p={3} borderTopWidth="1px" borderColor="gray.200" fontSize="xs" color="gray.400">
        <Text textTransform="uppercase" letterSpacing="wide">
          {role}
        </Text>
      </Box>
    </Box>
  )
}
