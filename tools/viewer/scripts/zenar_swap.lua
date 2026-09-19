-- Debug camera plus helm swap, for the two-copies rule (CLAUDE.md, testing a
-- mesh, method 3): the real copy and the diagnostic copy photographed in a
-- single run. It is zenar_viewer.lua's circle - front, side, back, other side,
-- PERIOD seconds each after SETTLE - with the helm changed on the same clock,
-- at the start of every circle, so each stop is seen under both helms and no
-- stop straddles a change (the new-armor session's correction: two independent
-- timers drift). Used instead of zenar_viewer.omwscripts, never beside it.
-- The helms must be in the inventory already (AddItem in the --script-run card).
local camera = require('openmw.camera')
local self = require('openmw.self')
local types = require('openmw.types')
local util = require('openmw.util')

local DIST, HEIGHT, PITCH, PERIOD, SETTLE = 190, 80, 0.12, 6, 3
local STOPS = { 0, math.pi / 2, math.pi, -math.pi / 2 }
local HELMS = { 'chitin helm', 'chitin_mask_helm' }
local t, worn = 0, 0

local function wear(k)
    -- setEquipment replaces the whole table: start from what is worn
    local eq = types.Actor.getEquipment(self)
    eq[types.Actor.EQUIPMENT_SLOT.Helmet] = HELMS[k]
    types.Actor.setEquipment(self, eq)
    worn = k
end

return {
    engineHandlers = {
        onUpdate = function(dt)
            t = t + dt
            if t < SETTLE then return end
            local step = math.floor((t - SETTLE) / PERIOD)
            local helm = math.floor(step / #STOPS) % #HELMS + 1
            if helm ~= worn then wear(helm) end
            local yaw = self.rotation:getYaw() + STOPS[step % #STOPS + 1]
            local out = util.vector3(math.sin(yaw), math.cos(yaw), 0)
            camera.setMode(camera.MODE.Static)
            camera.setStaticPosition(self.position + out * DIST + util.vector3(0, 0, HEIGHT))
            camera.setYaw(yaw + math.pi)
            camera.setPitch(PITCH)
        end,
    },
}
